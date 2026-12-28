from models.access_control import AccessBan, AccessLog, AccessRule
from models.analytics import ApiRequest
from models.app import App, AppInstall
from models.app_version import AppVersion
from models.audit import ApiKey, AuditLog

# Registered so Base.metadata.create_all() builds their tables at startup. These
# were previously only imported lazily inside command handlers (AFTER create_all),
# so auth_flows + the service_* tables were never created → FLOW.LIST and the
# services/certs/keys/network admin pages failed with "no such table".
from models.auth_flow import AuthFlow
from models.compliance import (
    AuditStreamTarget,
    ComplianceStatus,
    DataProcessingAgreement,
    DataProcessingAgreementAcceptance,
)
from models.consent import ConsentType, UserConsent
from models.contact import ContactMessageDB
from models.device_auth import DeviceAuthGrant
from models.domain_idp import DomainIdpMapping
from models.download import Download
from models.download_entitlement import DownloadEntitlement
from models.download_link_nonce import DownloadLinkNonce
from models.email_change import EmailChangeRequest
from models.email_otp import EmailOTPCode
from models.enterprise import EnterpriseConnection, LdapDirectoryConfig, ScimGroup
from models.entitlement import Entitlement, UserEntitlementOverride
from models.entity import Entity
from models.execute_idempotency_key import ExecuteIdempotencyKey
from models.experiment import ExperimentAssignment, ExperimentEvent, ExperimentModel
from models.feature_flag import FeatureFlagModel, FeatureFlagOverride
from models.feedback import Feedback
from models.guest_session import GuestSession
from models.keep import KeepObject, KeepSearchDoc, KeepSyncCursor, KeepSyncDelta
from models.launch_offer_claim import LaunchOfferClaim
from models.license import License
from models.license_machine import LicenseMachine
from models.magic_link import MagicLinkToken

# Registered so Base.metadata.create_all() builds these tables at startup, and so
# `import models` puts them in Base.metadata. magic_link_used_jti persists consumed
# magic-link JTIs (single-use replay guard, cross-worker); execute_idempotency_keys
# is the DB-backed Idempotency-Key replay store for POST /execute (cross-worker).
from models.magic_link_security import MagicLinkUsedJti
from models.mail_delivery import MailDeliveryAttempt, MailDeliveryJob
from models.mfa import MFADevice, MFARecoveryCode
from models.oidc import OIDCAuthorizationCode, OIDCClient, OIDCClientSecret
from models.oidc_consent import OidcConsentGrant
from models.organization import Organization, OrganizationDomain
from models.permission import Permission, Role, RolePermission, UserRole
from models.processed_webhook_event import ProcessedWebhookEvent
from models.product import Product
from models.runtime_config import RuntimeConfig
from models.saml import SAMLConfiguration
from models.security_alert import SecurityAlertCursor, SecurityAlertGroup
from models.security_audit import SecurityAuditEntry, SecurityAuditHead
from models.service import (
    CertRecord,
    NetworkNamespace,
    SecretAuditLog,
    SecretLease,
    ServiceBackupRecord,
    ServiceConfig,
    ServiceDiscoveryEntry,
    ServiceRegistration,
    ServiceStack,
)
from models.social_link import SocialLink
from models.system_settings import AuditLogArchive, AuditRetentionPolicy, BackupRecord, ReadReplica
from models.team import Invite, Team, TeamMember

# Registered here so `import models` puts used_reset_tokens in Base.metadata and
# create_all builds it at startup. Previously the model lived only inside
# services.reset_token_store and was imported lazily INSIDE reset_password()
# (AFTER create_all ran), so the table was never created on a fresh DB → reset
# failed with "no such table: used_reset_tokens" (Audit B5).
from models.used_reset_token import UsedResetToken
from models.user import Session, User
from models.webhook import WebhookDelivery, WebhookEndpoint, WebhookQueueItem

__all__ = [
    "AccessBan",
    "AccessLog",
    "AccessRule",
    "ApiKey",
    "ApiRequest",
    "App",
    "AppInstall",
    "AppVersion",
    "AuditLog",
    "AuditLogArchive",
    "AuditRetentionPolicy",
    "AuditStreamTarget",
    "BackupRecord",
    "ComplianceStatus",
    "ConsentType",
    "ContactMessageDB",
    "DataProcessingAgreement",
    "DataProcessingAgreementAcceptance",
    "DeviceAuthGrant",
    "DomainIdpMapping",
    "Download",
    "DownloadEntitlement",
    "DownloadLinkNonce",
    "EmailChangeRequest",
    "EmailOTPCode",
    "EnterpriseConnection",
    "Entitlement",
    "Entity",
    "ExecuteIdempotencyKey",
    "ExperimentAssignment",
    "ExperimentEvent",
    "ExperimentModel",
    "FeatureFlagModel",
    "FeatureFlagOverride",
    "Feedback",
    "GuestSession",
    "Invite",
    "KeepObject",
    "KeepSearchDoc",
    "KeepSyncCursor",
    "KeepSyncDelta",
    "LaunchOfferClaim",
    "LdapDirectoryConfig",
    "License",
    "LicenseMachine",
    "MFADevice",
    "MFARecoveryCode",
    "MagicLinkToken",
    "MagicLinkUsedJti",
    "MailDeliveryAttempt",
    "MailDeliveryJob",
    "OIDCAuthorizationCode",
    "OIDCClient",
    "OIDCClientSecret",
    "OidcConsentGrant",
    "Organization",
    "OrganizationDomain",
    "Permission",
    "ProcessedWebhookEvent",
    "Product",
    "ReadReplica",
    "Role",
    "RolePermission",
    "RuntimeConfig",
    "SAMLConfiguration",
    "ScimGroup",
    "SecurityAlertCursor",
    "SecurityAlertGroup",
    "SecurityAuditEntry",
    "SecurityAuditHead",
    "Session",
    "SocialLink",
    "Team",
    "TeamMember",
    "UsedResetToken",
    "User",
    "UserConsent",
    "UserEntitlementOverride",
    "UserRole",
    "WebhookDelivery",
    "WebhookEndpoint",
    "WebhookQueueItem",
]
