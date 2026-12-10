"""SAML 2.0 SSO service — SP metadata, AuthnRequest, response parsing, signature
verification, user provisioning, and logout.

Uses stdlib xml.etree.ElementTree for field extraction, and signxml (lxml-backed)
for XML-DSig signature verification with standards EXCLUSIVE canonicalization
(xml-exc-c14n#) against the pinned IdP certificate — so signed assertions from real
IdPs (Okta/Azure/ADFS/Keycloak) verify correctly. (NXT-35)
"""

import base64
import logging
import uuid
import zlib
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode
from xml.etree.ElementTree import Element, SubElement, tostring, fromstring

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from models.saml import SAMLConfiguration
from models.user import User
from utils.errors import AuthError, NotFoundError
from utils.security import create_access_token, create_refresh_token, hash_token

logger = logging.getLogger("bastion.saml")


# ---------------------------------------------------------------------------
# SAML XML namespaces
# ---------------------------------------------------------------------------
NS_SAML = "urn:oasis:names:tc:SAML:2.0:assertion"
NS_SAMLP = "urn:oasis:names:tc:SAML:2.0:protocol"
NS_MD = "urn:oasis:names:tc:SAML:2.0:metadata"
NS_DS = "http://www.w3.org/2000/09/xmldsig#"

DEFAULT_ATTRIBUTE_MAPPING = {
    "email": "urn:oid:0.9.2342.19200300.100.1.3",
    "display_name": "urn:oid:2.16.840.1.113730.3.1.241",
    "first_name": "urn:oid:2.5.4.42",
    "last_name": "urn:oid:2.5.4.4",
}


# ---------------------------------------------------------------------------
# Custom exception
# ---------------------------------------------------------------------------
class SAMLError(AuthError):
    """Raised on any SAML protocol error."""

    def __init__(self, message: str = "SAML authentication failed"):
        super().__init__(message)


# ---------------------------------------------------------------------------
# Pydantic models (for in-memory / API transport)
# ---------------------------------------------------------------------------
class SAMLConfig(BaseModel):
    """Identity Provider SAML configuration (transient, API-layer)."""
    entity_id: str
    sso_url: str
    slo_url: str = ""
    certificate: str = ""
    sp_entity_id: str = ""
    sp_acs_url: str = ""
    sp_slo_url: str = ""
    attribute_mapping: dict[str, str] = Field(
        default_factory=lambda: DEFAULT_ATTRIBUTE_MAPPING.copy()
    )


class SAMLAssertion(BaseModel):
    """Parsed data from a SAML Response assertion."""
    name_id: str
    assertion_id: str = ""
    attributes: dict[str, list[str]] = Field(default_factory=dict)
    session_index: str = ""
    issuer: str = ""
    audience: str = ""
    destination: str = ""
    recipient: str = ""
    in_response_to: str = ""
    not_before: datetime | None = None
    not_on_or_after: datetime | None = None
    subject_not_on_or_after: datetime | None = None


# ---------------------------------------------------------------------------
# In-memory store for pending AuthnRequests (ID -> timestamp)
# ---------------------------------------------------------------------------
_pending_requests: dict[str, datetime] = {}

# Assertion IDs already accepted (ID -> time after which the assertion is no
# longer valid anyway), so a captured response cannot be posted a second time.
_seen_assertions: dict[str, datetime] = {}
_MAX_SEEN_ASSERTIONS = 50000


def _remember_assertion(assertion_id: str, not_on_or_after: datetime | None) -> None:
    """Refuse an assertion ID that was already accepted, then record it."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    for aid in [a for a, until in _seen_assertions.items() if until < now]:
        del _seen_assertions[aid]
    if assertion_id in _seen_assertions:
        raise SAMLError("SAML assertion was already used")
    if len(_seen_assertions) >= _MAX_SEEN_ASSERTIONS:
        raise SAMLError("SAML sign-in is busy, try again shortly")
    until = not_on_or_after
    if until is not None and until.tzinfo is not None:
        until = until.astimezone(timezone.utc).replace(tzinfo=None)
    limit = now + timedelta(hours=1)
    _seen_assertions[assertion_id] = min(until, limit) if until else limit


def _cleanup_pending() -> None:
    """Remove expired pending requests (older than 10 min)."""
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=10)
    expired = [rid for rid, ts in _pending_requests.items() if ts < cutoff]
    for rid in expired:
        del _pending_requests[rid]


# ---------------------------------------------------------------------------
# DB helpers
# ---------------------------------------------------------------------------
async def get_saml_config_for_app(db: AsyncSession, app_id: str) -> SAMLConfiguration | None:
    """Look up SAML configuration by app_id."""
    result = await db.execute(
        select(SAMLConfiguration).where(SAMLConfiguration.app_id == app_id)
    )
    return result.scalar_one_or_none()


def _db_config_to_saml_config(cfg: SAMLConfiguration) -> SAMLConfig:
    """Convert a DB row to the transient SAMLConfig model."""
    return SAMLConfig(
        entity_id=cfg.idp_entity_id,
        sso_url=cfg.idp_sso_url,
        slo_url=cfg.idp_slo_url or "",
        certificate=cfg.idp_certificate or "",
        sp_entity_id=cfg.sp_entity_id,
        sp_acs_url=cfg.sp_acs_url,
        sp_slo_url=cfg.sp_slo_url or "",
        attribute_mapping=cfg.attribute_mapping or DEFAULT_ATTRIBUTE_MAPPING.copy(),
    )


# ---------------------------------------------------------------------------
# SP Metadata
# ---------------------------------------------------------------------------
def generate_sp_metadata(config: SAMLConfig | None = None) -> str:
    """Generate XML metadata document for this Service Provider."""
    settings = get_settings()
    sp_entity = (config.sp_entity_id if config else "") or f"{settings.app_name}-sp"
    acs_url = (config.sp_acs_url if config else "") or f"{settings.api_prefix}/auth/saml/acs"
    slo_url = ""
    if config:
        slo_url = config.sp_slo_url or ""

    root = Element(f"{{{NS_MD}}}EntityDescriptor")
    root.set("xmlns:md", NS_MD)
    root.set("entityID", sp_entity)

    sp_sso = SubElement(root, f"{{{NS_MD}}}SPSSODescriptor")
    sp_sso.set("AuthnRequestsSigned", "false")
    sp_sso.set("WantAssertionsSigned", "true")
    sp_sso.set("protocolSupportEnumeration", NS_SAMLP)

    # NameID format
    name_id = SubElement(sp_sso, f"{{{NS_MD}}}NameIDFormat")
    name_id.text = "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress"

    # Assertion Consumer Service
    acs = SubElement(sp_sso, f"{{{NS_MD}}}AssertionConsumerService")
    acs.set("Binding", "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST")
    acs.set("Location", acs_url)
    acs.set("index", "0")
    acs.set("isDefault", "true")

    # Single Logout Service (if configured)
    if slo_url:
        sls = SubElement(sp_sso, f"{{{NS_MD}}}SingleLogoutService")
        sls.set("Binding", "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST")
        sls.set("Location", slo_url)

    return tostring(root, encoding="unicode", xml_declaration=True)


# ---------------------------------------------------------------------------
# AuthnRequest
# ---------------------------------------------------------------------------
def create_authn_request(config: SAMLConfig, relay_state: str = "") -> tuple[str, str]:
    """Build a SAML AuthnRequest and return (request_id, redirect_url).

    Uses HTTP-Redirect binding (deflate + base64 + URL-encode).
    """
    _cleanup_pending()

    request_id = f"_bastion_{uuid.uuid4().hex}"
    issue_instant = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M:%SZ")
    sp_entity = config.sp_entity_id or f"{get_settings().app_name}-sp"
    acs_url = config.sp_acs_url or f"{get_settings().api_prefix}/auth/saml/acs"

    root = Element(f"{{{NS_SAMLP}}}AuthnRequest")
    root.set("xmlns:samlp", NS_SAMLP)
    root.set("xmlns:saml", NS_SAML)
    root.set("ID", request_id)
    root.set("Version", "2.0")
    root.set("IssueInstant", issue_instant)
    root.set("Destination", config.sso_url)
    root.set("AssertionConsumerServiceURL", acs_url)
    root.set("ProtocolBinding", "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST")

    issuer = SubElement(root, f"{{{NS_SAML}}}Issuer")
    issuer.text = sp_entity

    name_id_policy = SubElement(root, f"{{{NS_SAMLP}}}NameIDPolicy")
    name_id_policy.set("Format", "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress")
    name_id_policy.set("AllowCreate", "true")

    xml_bytes = tostring(root, encoding="unicode").encode("utf-8")

    # Deflate (raw, no zlib header) then base64-encode
    deflated = zlib.compress(xml_bytes)[2:-4]  # strip zlib header/checksum
    b64_request = base64.b64encode(deflated).decode("ascii")

    # Record as pending
    _pending_requests[request_id] = datetime.now(timezone.utc).replace(tzinfo=None)

    params: dict[str, str] = {"SAMLRequest": b64_request}
    if relay_state:
        params["RelayState"] = relay_state

    redirect_url = f"{config.sso_url}?{urlencode(params)}"
    return request_id, redirect_url


def build_login_relay_state(app_id: str, relay_state: str = "") -> str:
    """Encode app_id in RelayState so ACS can resolve the SAML config reliably."""
    if not relay_state:
        return app_id
    if relay_state == app_id or relay_state.startswith(f"{app_id}:"):
        return relay_state
    if relay_state.startswith("http://") or relay_state.startswith("https://"):
        return f"{app_id}:{relay_state}"
    return f"{app_id}:{relay_state}"


# ---------------------------------------------------------------------------
# XML signature verification using cryptography
# ---------------------------------------------------------------------------
def _normalize_pem_cert(raw: str) -> bytes:
    """Ensure a certificate string is valid PEM (add headers if missing)."""
    cleaned = raw.strip()
    if not cleaned.startswith("-----BEGIN"):
        # Strip any whitespace / newlines that were stored bare
        b64_only = cleaned.replace("\n", "").replace("\r", "").replace(" ", "")
        cleaned = (
            "-----BEGIN CERTIFICATE-----\n"
            + "\n".join(b64_only[i:i+64] for i in range(0, len(b64_only), 64))
            + "\n-----END CERTIFICATE-----"
        )
    return cleaned.encode("utf-8")


def _find_element(root: Element, ns: str, local: str) -> Element | None:
    """Recursively find the first element matching {ns}local."""
    tag = f"{{{ns}}}{local}"
    if root.tag == tag:
        return root
    for child in root:
        found = _find_element(child, ns, local)
        if found is not None:
            return found
    return None


def _find_all_elements(root: Element, ns: str, local: str) -> list[Element]:
    """Recursively find all elements matching {ns}local."""
    tag = f"{{{ns}}}{local}"
    results: list[Element] = []
    if root.tag == tag:
        results.append(root)
    for child in root:
        results.extend(_find_all_elements(child, ns, local))
    return results


def _parse_saml_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _verify_saml_signature(xml_bytes: bytes, cert_pem: str) -> set[str]:
    """Verify the XML-DSig signature(s) on a SAML payload and return the set of
    signed element IDs.

    Uses signxml (lxml-backed) which performs standards EXCLUSIVE canonicalization
    (xml-exc-c14n#, the SAML default), enveloped-signature transform handling,
    digest verification, and RSA/EC signature verification against the pinned IdP
    certificate — verified against the ORIGINAL received bytes (re-serializing the
    tree would change canonicalization and break the digest). signxml also rejects
    weak algorithms (SHA-1) and applies XML-Signature-Wrapping hardening. Raises
    SAMLError on any verification failure (fails closed). (NXT-35)
    """
    from lxml import etree as _lxml
    from signxml import XMLVerifier

    cert = _normalize_pem_cert(cert_pem).decode("utf-8")
    # Hardened parser: no external-entity resolution, no network, no DTD loading —
    # defends against XXE + entity-expansion on attacker-controlled SAML XML (security audit).
    try:
        _parser = _lxml.XMLParser(
            resolve_entities=False, no_network=True, load_dtd=False,
            dtd_validation=False, huge_tree=False,
        )
        tree = _lxml.fromstring(xml_bytes, parser=_parser)
    except Exception as exc:
        raise SAMLError(f"Failed to parse SAML XML for verification: {exc}") from exc

    try:
        # expect_references=1: exactly one signed reference (a wrapped/forged extra
        # signed fragment is rejected). x509_cert pins the IdP certificate as the
        # only trusted signing key.
        results = XMLVerifier().verify(tree, x509_cert=cert, expect_references=1)
    except SAMLError:
        raise
    except Exception as exc:
        # InvalidSignature / InvalidDigest / InvalidCertificate / "no signature" etc.
        raise SAMLError(f"SAML signature verification failed: {type(exc).__name__}: {exc}") from exc

    rlist = results if isinstance(results, list) else [results]
    verified_ids: set[str] = set()
    for r in rlist:
        el = getattr(r, "signed_xml", None)
        if el is not None and el.get("ID"):
            verified_ids.add(el.get("ID"))
    if not verified_ids:
        raise SAMLError("SAML signature verified but covered no identifiable element")
    return verified_ids


# ---------------------------------------------------------------------------
# Response parsing
# ---------------------------------------------------------------------------
def parse_saml_response(response_b64: str, config: SAMLConfig) -> SAMLAssertion:
    """Decode a base64 SAML Response, validate signature + structure, extract assertion."""
    try:
        xml_bytes = base64.b64decode(response_b64)
    except Exception as exc:
        raise SAMLError(f"Failed to decode SAML response: {exc}") from exc

    # Reject any DTD / entity declaration before parsing. A SAML Response never
    # legitimately carries a DTD, and a DTD is the vector for XML entity-expansion
    # ("billion laughs") DoS against this UNAUTHENTICATED ACS endpoint (security audit).
    # Fail closed — this guards both the stdlib ElementTree and the lxml parse below.
    # The whole document is scanned, and only UTF-8 is accepted: a UTF-16 or
    # UTF-32 document would hide the markers from a byte scan.
    _doc = xml_bytes.lstrip()
    if _doc[:2] in (bytes.fromhex("fffe"), bytes.fromhex("feff")) or bytes(1) in _doc[:64]:
        raise SAMLError("SAML response must be UTF-8 encoded")
    try:
        _doc.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SAMLError("SAML response must be UTF-8 encoded") from exc
    _upper = _doc.upper()
    if b"<!DOCTYPE" in _upper or b"<!ENTITY" in _upper:
        raise SAMLError("SAML response contains a DTD/entity declaration — rejected")
    _decl_end = _doc.find(b"?>") if _doc.startswith(b"<?xml") else -1
    if _decl_end != -1 and b"ENCODING" in _upper[:_decl_end]:
        _decl = _upper[:_decl_end].replace(b"'", b'"').replace(b" ", b"")
        if b'ENCODING="UTF-8"' not in _decl:
            raise SAMLError("SAML response must be UTF-8 encoded")

    try:
        root = fromstring(xml_bytes)
    except Exception as exc:
        raise SAMLError(f"Failed to parse SAML response XML: {exc}") from exc

    if root.tag != f"{{{NS_SAMLP}}}Response":
        raise SAMLError("SAML payload is not a SAML Response")

    # Check top-level status
    status_code_el = _find_element(root, NS_SAMLP, "StatusCode")
    if status_code_el is not None:
        status_value = status_code_el.get("Value", "")
        if "Success" not in status_value:
            raise SAMLError(f"SAML response indicates failure: {status_value}")

    # Signature verification — REQUIRED. Refuse to process unsigned responses or
    # those for which we have no IdP certificate to verify against.
    if not config.certificate:
        raise SAMLError(
            "Refusing to process SAML response: no IdP certificate configured. "
            "Set idp_certificate via SAML.CONFIG_UPDATE before enabling SSO."
        )

    # Reject multiple assertions outright -- a wrapped/forged extra assertion is a
    # classic XML Signature Wrapping (XSW) vector. Exactly one Assertion allowed.
    all_assertions = _find_all_elements(root, NS_SAML, "Assertion")
    if len(all_assertions) != 1:
        raise SAMLError("SAML response must contain exactly one Assertion")
    assertion_el = all_assertions[0]

    # Find the signature as a DIRECT child (a recursive search would conflate a
    # Response-level signature with an assertion-level one).
    resp_sig = None
    for _child in root:
        if _child.tag == f"{{{NS_DS}}}Signature":
            resp_sig = _child
            break
    assertion_sig = None
    for _child in assertion_el:
        if _child.tag == f"{{{NS_DS}}}Signature":
            assertion_sig = _child
            break

    if resp_sig is None and assertion_sig is None:
        raise SAMLError("SAML response has no signature to verify")

    # Verify the XML-DSig signature against the ORIGINAL bytes (exclusive c14n via
    # signxml), then bind the verified element to what we consume: the signature
    # must cover the Response (which transitively covers the single allowed
    # assertion) or the assertion itself. (NXT-35)
    verified_ids = _verify_saml_signature(xml_bytes, config.certificate)
    if not (root.get("ID", "") in verified_ids or assertion_el.get("ID", "") in verified_ids):
        raise SAMLError("SAML signature does not cover the consumed assertion")

    # Use the validated element, never a fresh recursive find.
    assertion = assertion_el
    if assertion is None:
        raise SAMLError("No Assertion found in SAML response")

    issuer = ""
    issuer_el = _find_element(assertion, NS_SAML, "Issuer") or _find_element(root, NS_SAML, "Issuer")
    if issuer_el is not None and issuer_el.text:
        issuer = issuer_el.text.strip()

    # NameID
    name_id_el = _find_element(assertion, NS_SAML, "NameID")
    if name_id_el is None or not name_id_el.text:
        raise SAMLError("No NameID found in SAML assertion")
    name_id = name_id_el.text.strip()

    # Session index from AuthnStatement
    session_index = ""
    authn_stmt = _find_element(assertion, NS_SAML, "AuthnStatement")
    if authn_stmt is not None:
        session_index = authn_stmt.get("SessionIndex", "")

    # Conditions — NotOnOrAfter
    not_before: datetime | None = None
    not_on_or_after: datetime | None = None
    audience = ""
    conditions = _find_element(assertion, NS_SAML, "Conditions")
    if conditions is not None:
        not_before = _parse_saml_datetime(conditions.get("NotBefore"))
        not_on_or_after = _parse_saml_datetime(conditions.get("NotOnOrAfter"))
        audience_el = _find_element(conditions, NS_SAML, "Audience")
        if audience_el is not None and audience_el.text:
            audience = audience_el.text.strip()

    subject_not_on_or_after: datetime | None = None
    recipient = ""
    subject_confirmation_data = _find_element(assertion, NS_SAML, "SubjectConfirmationData")
    if subject_confirmation_data is not None:
        recipient = subject_confirmation_data.get("Recipient", "").strip()
        subject_not_on_or_after = _parse_saml_datetime(subject_confirmation_data.get("NotOnOrAfter"))

    # Attributes
    attributes: dict[str, list[str]] = {}
    attr_stmt = _find_element(assertion, NS_SAML, "AttributeStatement")
    if attr_stmt is not None:
        for attr_el in attr_stmt:
            if not attr_el.tag.endswith("}Attribute"):
                continue
            attr_name = attr_el.get("Name", "")
            values = []
            for val_el in attr_el:
                if val_el.text:
                    values.append(val_el.text.strip())
            if attr_name:
                attributes[attr_name] = values

    return SAMLAssertion(
        name_id=name_id,
        assertion_id=assertion_el.get("ID", "").strip(),
        attributes=attributes,
        session_index=session_index,
        issuer=issuer,
        audience=audience,
        destination=root.get("Destination", "").strip(),
        recipient=recipient,
        in_response_to=root.get("InResponseTo", "").strip(),
        not_before=not_before,
        not_on_or_after=not_on_or_after,
        subject_not_on_or_after=subject_not_on_or_after,
    )


# ---------------------------------------------------------------------------
# Attribute mapping
# ---------------------------------------------------------------------------
def map_saml_attributes(assertion: SAMLAssertion, mapping: dict[str, str]) -> dict:
    """Map SAML attribute OIDs/names to user-friendly field names.

    ``mapping`` is {user_field: saml_attribute_name}.
    Returns a dict of user_field -> first_value (or None).
    """
    result: dict[str, str | None] = {}
    for field_name, saml_attr in mapping.items():
        values = assertion.attributes.get(saml_attr, [])
        result[field_name] = values[0] if values else None

    # Always include name_id as email fallback
    if "email" not in result or result["email"] is None:
        result["email"] = assertion.name_id

    return result


# ---------------------------------------------------------------------------
# Condition validation
# ---------------------------------------------------------------------------
def validate_saml_conditions(assertion: SAMLAssertion) -> bool:
    """Check that the assertion has not expired based on NotOnOrAfter.

    Returns True if valid, False if expired.
    """
    # Use a tz-aware 'now' so comparisons work whether the IdP sent naive or
    # 'Z'/offset-aware timestamps (the latter is the common real-world case).
    now = datetime.now(timezone.utc)
    skew = timedelta(minutes=2)

    if assertion.not_before is not None:
        not_before = assertion.not_before
        if not_before.tzinfo is None:
            not_before = not_before.replace(tzinfo=timezone.utc)
        if now + skew < not_before:
            return False

    if assertion.not_on_or_after is not None:
        deadline = assertion.not_on_or_after
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        if now >= deadline:
            return False

    if assertion.subject_not_on_or_after is not None:
        subject_deadline = assertion.subject_not_on_or_after
        if subject_deadline.tzinfo is None:
            subject_deadline = subject_deadline.replace(tzinfo=timezone.utc)
        if now >= subject_deadline:
            return False

    return True


def validate_saml_assertion(assertion: SAMLAssertion, config: SAMLConfig) -> None:
    """Validate issuer, audience, ACS destination, recipient, timing, and request correlation."""
    expected_acs = config.sp_acs_url or f"{get_settings().api_prefix}/auth/saml/acs"

    # Fail closed: when the SP has the counterpart configured, the corresponding
    # assertion field is REQUIRED and must match. An attacker who omits Issuer /
    # Audience / Recipient must NOT be able to skip the check (cross-IdP reuse,
    # audience confusion, and recipient/replay bypass otherwise).
    if config.entity_id:
        if not assertion.issuer:
            raise SAMLError("SAML assertion is missing a required Issuer")
        if assertion.issuer != config.entity_id:
            raise SAMLError("SAML assertion issuer does not match configured IdP")

    # The audience is always required: without it an assertion issued by the
    # same IdP for a different service provider would be accepted here.
    if not config.sp_entity_id:
        raise SAMLError("SAML is not fully configured: the service provider entity ID is missing")
    if not assertion.audience:
        raise SAMLError("SAML assertion is missing a required Audience")
    if assertion.audience != config.sp_entity_id:
        raise SAMLError("SAML assertion audience does not match this service provider")

    # Recipient is mandatory in the SAML Web SSO profile (SubjectConfirmationData).
    if not assertion.recipient:
        raise SAMLError("SAML assertion is missing a required Recipient")
    if assertion.recipient != expected_acs:
        raise SAMLError("SAML assertion recipient does not match ACS URL")

    # Destination, when present, must match; it is optional on the IdP side.
    if assertion.destination and assertion.destination != expected_acs:
        raise SAMLError("SAML response destination does not match ACS URL")

    if not validate_saml_conditions(assertion):
        raise SAMLError("SAML assertion conditions are not valid")

    if assertion.in_response_to:
        _cleanup_pending()
        created_at = _pending_requests.pop(assertion.in_response_to, None)
        if created_at is None:
            raise SAMLError("SAML response does not match a pending AuthnRequest")
        if created_at < datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=10):
            raise SAMLError("SAML response corresponds to an expired AuthnRequest")

    if not assertion.assertion_id:
        raise SAMLError("SAML assertion is missing a required ID")
    _remember_assertion(
        assertion.assertion_id,
        assertion.subject_not_on_or_after or assertion.not_on_or_after,
    )


# ---------------------------------------------------------------------------
# User provisioning (create or update from SAML assertion)
# ---------------------------------------------------------------------------
async def provision_saml_user(
    db: AsyncSession,
    assertion: SAMLAssertion,
    attribute_mapping: dict[str, str],
) -> User:
    """Find or create a user from SAML assertion attributes.

    After SAML validates, this creates or updates the local user record and
    returns it so the caller can issue a normal Bastionary JWT.
    """
    mapped = map_saml_attributes(assertion, attribute_mapping)
    email = mapped.get("email")
    if not email:
        raise SAMLError("SAML assertion did not provide an email address")

    # Lookup existing user by email
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    display_parts = []
    if mapped.get("first_name"):
        display_parts.append(mapped["first_name"])
    if mapped.get("last_name"):
        display_parts.append(mapped["last_name"])
    display_name = " ".join(display_parts) if display_parts else mapped.get("display_name")

    if user:
        # Linking by email alone would let whoever controls a SAML connection
        # sign in as any existing account, so the link is checked first.
        if user.is_superadmin:
            raise SAMLError("This account cannot sign in through SAML")
        if not user.is_active:
            raise SAMLError("This account is disabled")
        if user.oauth_provider == "saml":
            if not user.oauth_id or user.oauth_id != assertion.name_id:
                raise SAMLError("SAML identity does not match the linked account")
        elif not get_settings().saml_allow_account_linking:
            raise SAMLError(
                "An account with this email already exists and is not linked to SAML"
            )
        # Update display name if provided and different
        if display_name and display_name != user.display_name:
            user.display_name = display_name
        # Mark as SSO user
        if user.oauth_provider != "saml":
            user.oauth_provider = "saml"
            user.oauth_id = assertion.name_id
        # SSO users are auto-verified
        if not user.email_verified:
            user.email_verified = True
        await db.flush()
        await db.refresh(user)
    else:
        # Create new user — generate a username from email
        username = email.split("@")[0]
        # Deduplicate username
        base_username = username
        suffix = 0
        while True:
            existing = await db.execute(select(User).where(User.username == username))
            if existing.scalar_one_or_none() is None:
                break
            suffix += 1
            username = f"{base_username}{suffix}"

        import secrets
        user = User(
            email=email,
            username=username,
            # SAML users don't have a local password — set a random one
            password_hash=secrets.token_hex(32),
            display_name=display_name or username,
            oauth_provider="saml",
            oauth_id=assertion.name_id,
            email_verified=True,
            is_active=True,
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)

    return user


# ---------------------------------------------------------------------------
# JWT session creation (post-SAML)
# ---------------------------------------------------------------------------
async def create_saml_session(
    db: AsyncSession,
    user: User,
    ip: str | None = None,
) -> dict:
    """Create a Bastionary JWT session for a SAML-authenticated user.

    Returns the same dict shape as auth_svc.login (access_token, refresh_token, user).
    """
    from services.auth import create_login_session

    # Same session-bound tokens (sid claim) as every other sign-in path.
    result = await create_login_session(db, user, ip=ip, device="SAML SSO")
    return {
        "access_token": result["access_token"],
        "refresh_token": result["refresh_token"],
        "token_type": "bearer",
        "user": user,
    }


# ---------------------------------------------------------------------------
# Logout request
# ---------------------------------------------------------------------------
def build_saml_logout_request(
    config: SAMLConfig,
    name_id: str,
    session_index: str,
) -> str:
    """Build a SAML LogoutRequest XML string for Single Logout.

    Returns the raw XML (not encoded) — caller can deflate + b64 for redirect
    or embed in a POST form.
    """
    if not config.slo_url:
        raise SAMLError("Single Logout URL not configured for this IdP")

    request_id = f"_bastion_lo_{uuid.uuid4().hex}"
    issue_instant = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M:%SZ")
    sp_entity = config.sp_entity_id or f"{get_settings().app_name}-sp"

    root = Element(f"{{{NS_SAMLP}}}LogoutRequest")
    root.set("xmlns:samlp", NS_SAMLP)
    root.set("xmlns:saml", NS_SAML)
    root.set("ID", request_id)
    root.set("Version", "2.0")
    root.set("IssueInstant", issue_instant)
    root.set("Destination", config.slo_url)

    issuer = SubElement(root, f"{{{NS_SAML}}}Issuer")
    issuer.text = sp_entity

    name_id_el = SubElement(root, f"{{{NS_SAML}}}NameID")
    name_id_el.set("Format", "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress")
    name_id_el.text = name_id

    if session_index:
        si_el = SubElement(root, f"{{{NS_SAMLP}}}SessionIndex")
        si_el.text = session_index

    return tostring(root, encoding="unicode", xml_declaration=True)


def build_saml_logout_redirect(config: SAMLConfig, name_id: str, session_index: str) -> str:
    """Build a logout redirect URL with deflated LogoutRequest."""
    xml_str = build_saml_logout_request(config, name_id, session_index)
    xml_bytes = xml_str.encode("utf-8")
    deflated = zlib.compress(xml_bytes)[2:-4]
    b64_request = base64.b64encode(deflated).decode("ascii")
    return f"{config.slo_url}?{urlencode({'SAMLRequest': b64_request})}"


# ---------------------------------------------------------------------------
# Config CRUD helpers
# ---------------------------------------------------------------------------
async def get_saml_config(db: AsyncSession, app_id: str) -> dict:
    """Get SAML configuration for an app, or raise NotFoundError."""
    cfg = await get_saml_config_for_app(db, app_id)
    if not cfg:
        raise NotFoundError("SAML configuration", app_id)
    return {
        "id": cfg.id,
        "app_id": cfg.app_id,
        "idp_entity_id": cfg.idp_entity_id,
        "idp_sso_url": cfg.idp_sso_url,
        "idp_slo_url": cfg.idp_slo_url,
        "idp_certificate": cfg.idp_certificate[:80] + "..." if cfg.idp_certificate and len(cfg.idp_certificate) > 80 else cfg.idp_certificate,
        "sp_entity_id": cfg.sp_entity_id,
        "sp_acs_url": cfg.sp_acs_url,
        "sp_slo_url": cfg.sp_slo_url,
        "attribute_mapping": cfg.attribute_mapping,
        "enabled": cfg.enabled,
        "created_at": cfg.created_at.isoformat() if cfg.created_at else None,
        "updated_at": cfg.updated_at.isoformat() if cfg.updated_at else None,
    }


async def upsert_saml_config(
    db: AsyncSession,
    app_id: str,
    idp_entity_id: str,
    idp_sso_url: str,
    sp_entity_id: str,
    sp_acs_url: str,
    idp_slo_url: str = "",
    idp_certificate: str = "",
    sp_slo_url: str = "",
    attribute_mapping: dict[str, str] | None = None,
    enabled: bool = True,
) -> dict:
    """Create or update SAML configuration for an app."""
    cfg = await get_saml_config_for_app(db, app_id)
    if cfg:
        cfg.idp_entity_id = idp_entity_id
        cfg.idp_sso_url = idp_sso_url
        cfg.idp_slo_url = idp_slo_url
        cfg.idp_certificate = idp_certificate
        cfg.sp_entity_id = sp_entity_id
        cfg.sp_acs_url = sp_acs_url
        cfg.sp_slo_url = sp_slo_url
        if attribute_mapping is not None:
            cfg.attribute_mapping = attribute_mapping
        cfg.enabled = enabled
    else:
        cfg = SAMLConfiguration(
            app_id=app_id,
            idp_entity_id=idp_entity_id,
            idp_sso_url=idp_sso_url,
            idp_slo_url=idp_slo_url,
            idp_certificate=idp_certificate,
            sp_entity_id=sp_entity_id,
            sp_acs_url=sp_acs_url,
            sp_slo_url=sp_slo_url,
            attribute_mapping=attribute_mapping or DEFAULT_ATTRIBUTE_MAPPING.copy(),
            enabled=enabled,
        )
        db.add(cfg)

    await db.flush()
    await db.refresh(cfg)
    return await get_saml_config(db, app_id)
