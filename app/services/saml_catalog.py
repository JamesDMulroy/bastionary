"""Preset SAML IdP catalog for enterprise self-serve setup."""

from __future__ import annotations

from copy import deepcopy

from utils.errors import NotFoundError, ValidationError


_PRESETS: dict[str, dict] = {
    "okta": {
        "key": "okta",
        "name": "Okta",
        "description": "Okta Workforce Identity tenant using app metadata or org subdomain.",
        "required_fields": ["okta_domain", "app_slug"],
        "optional_fields": ["idp_entity_id", "idp_sso_url", "metadata_url", "idp_slo_url", "idp_certificate"],
        "config_template": {
            "metadata_url": "https://{okta_domain}/app/{app_slug}/sso/saml/metadata",
            "idp_entity_id": "http://www.okta.com/{app_slug}",
            "idp_sso_url": "https://{okta_domain}/app/{app_slug}/sso/saml",
            "idp_slo_url": "https://{okta_domain}/app/{app_slug}/slo/saml",
        },
    },
    "azure-ad": {
        "key": "azure-ad",
        "name": "Microsoft Entra ID",
        "description": "Azure AD / Entra ID SAML app configuration.",
        "required_fields": ["tenant_id"],
        "optional_fields": ["app_id", "idp_entity_id", "idp_sso_url", "metadata_url", "idp_certificate"],
        "config_template": {
            "metadata_url": "https://login.microsoftonline.com/{tenant_id}/federationmetadata/2007-06/federationmetadata.xml",
            "idp_entity_id": "https://sts.windows.net/{tenant_id}/",
            "idp_sso_url": "https://login.microsoftonline.com/{tenant_id}/saml2",
            "idp_slo_url": "https://login.microsoftonline.com/{tenant_id}/saml2",
        },
    },
    "onelogin": {
        "key": "onelogin",
        "name": "OneLogin",
        "description": "OneLogin tenant with metadata endpoint and SAML endpoints.",
        "required_fields": ["subdomain", "app_id"],
        "optional_fields": ["idp_entity_id", "idp_sso_url", "metadata_url", "idp_certificate"],
        "config_template": {
            "metadata_url": "https://app.onelogin.com/saml/metadata/{app_id}",
            "idp_entity_id": "https://app.onelogin.com/saml/metadata/{app_id}",
            "idp_sso_url": "https://{subdomain}.onelogin.com/trust/saml2/http-post/sso/{app_id}",
            "idp_slo_url": "https://{subdomain}.onelogin.com/trust/saml2/http-redirect/slo/{app_id}",
        },
    },
    "keycloak": {
        "key": "keycloak",
        "name": "Keycloak",
        "description": "Self-hosted Keycloak realm acting as SAML IdP.",
        "required_fields": ["base_url", "realm"],
        "optional_fields": ["client_id", "idp_entity_id", "idp_sso_url", "metadata_url", "idp_certificate"],
        "config_template": {
            "metadata_url": "{base_url}/realms/{realm}/protocol/saml/descriptor",
            "idp_entity_id": "{base_url}/realms/{realm}",
            "idp_sso_url": "{base_url}/realms/{realm}/protocol/saml",
            "idp_slo_url": "{base_url}/realms/{realm}/protocol/saml",
        },
    },
}


def list_presets() -> list[dict]:
    return [deepcopy(v) for v in _PRESETS.values()]


def get_preset(key: str) -> dict:
    preset = _PRESETS.get(key)
    if not preset:
        raise NotFoundError("SAML preset", key)
    return deepcopy(preset)


def build_preset_config(key: str, variables: dict | None = None, overrides: dict | None = None) -> dict:
    preset = get_preset(key)
    variables = variables or {}
    overrides = overrides or {}

    missing = [field for field in preset["required_fields"] if not variables.get(field)]
    if missing:
        raise ValidationError(f"Missing required preset fields: {', '.join(missing)}")

    config = {}
    for field, value in preset["config_template"].items():
        try:
            config[field] = value.format(**variables)
        except KeyError as exc:
            raise ValidationError(f"Missing template field for preset {key}: {exc.args[0]}") from exc

    config.update({k: v for k, v in overrides.items() if v is not None})
    config["preset_key"] = preset["key"]
    config["preset_name"] = preset["name"]
    return config
