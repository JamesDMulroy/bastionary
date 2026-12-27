from models.user import User, Session
from models.team import Team, TeamMember, Invite
from models.permission import Role, Permission, RolePermission, UserRole
from models.app import App, AppInstall
from models.audit import AuditLog, ApiKey
from models.security_audit import SecurityAuditEntry, SecurityAuditHead
from models.security_alert import SecurityAlertCursor, SecurityAlertGroup
from models.license import License
from models.product import Product
from models.download import Download
from models.app_version import AppVersion
from models.webhook import WebhookEndpoint, WebhookDelivery, WebhookQueueItem
from models.processed_webhook_event import ProcessedWebhookEvent
from models.download_link_nonce import DownloadLinkNonce
from models.access_control import AccessRule, AccessBan, AccessLog
from models.saml import SAMLConfiguration
from models.mfa import MFADevice, MFARecoveryCode
from models.oidc import OIDCClient, OIDCAuthorizationCode, OIDCClientSecret
from models.feature_flag import FeatureFlagModel, FeatureFlagOverride
from models.analytics import ApiRequest
from models.social_link import SocialLink
from models.email_change import EmailChangeRequest
from models.domain_idp import DomainIdpMapping
from models.organization import Organization, OrganizationDomain
from models.oidc_consent import OidcConsentGrant
from models.entitlement import Entitlement, UserEntitlementOverride
from models.system_settings import BackupRecord, ReadReplica, AuditRetentionPolicy, AuditLogArchive
from models.consent import ConsentType, UserConsent
from models.mail_delivery import MailDeliveryJob, MailDeliveryAttempt
from models.contact import ContactMessageDB
from models.entity import Entity
from models.device_auth import DeviceAuthGrant
from models.guest_session import GuestSession
from models.magic_link import MagicLinkToken
from models.email_otp import EmailOTPCode
from models.runtime_config import RuntimeConfig
from models.license_machine import LicenseMachine
from models.keep import KeepObject, KeepSyncDelta, KeepSyncCursor, KeepSearchDoc
from models.launch_offer_claim import LaunchOfferClaim
from models.download_entitlement import DownloadEntitlement
from models.feedback import Feedback
from models.enterprise import EnterpriseConnection, LdapDirectoryConfig, ScimGroup
from models.experiment import ExperimentModel, ExperimentAssignment, ExperimentEvent
from models.compliance import (
    AuditStreamTarget, DataProcessingAgreement, DataProcessingAgreementAcceptance,
    ComplianceStatus,
)
# Registered here so `import models` puts used_reset_tokens in Base.metadata and
# create_all builds it at startup. Previously the model lived only inside
# services.reset_token_store and was imported lazily INSIDE reset_password()
# (AFTER create_all ran), so the table was never created on a fresh DB → reset
# failed with "no such table: used_reset_tokens" (Audit B5).
from models.used_reset_token import UsedResetToken
# Registered so Base.metadata.create_all() builds these tables at startup, and so
# `import models` puts them in Base.metadata. magic_link_used_jti persists consumed
# magic-link JTIs (single-use replay guard, cross-worker); execute_idempotency_keys
# is the DB-backed Idempotency-Key replay store for POST /execute (cross-worker).
from models.magic_link_security import MagicLinkUsedJti
from models.execute_idempotency_key import ExecuteIdempotencyKey
# Registered so Base.metadata.create_all() builds their tables at startup. These
# were previously only imported lazily inside command handlers (AFTER create_all),
# so auth_flows + the service_* tables were never created → FLOW.LIST and the
# services/certs/keys/network admin pages failed with "no such table".
from models.auth_flow import AuthFlow
from models.service import (
    ServiceRegistration, ServiceConfig, ServiceStack, ServiceDiscoveryEntry,
    SecretAuditLog, SecretLease, CertRecord, NetworkNamespace, ServiceBackupRecord,
)

__all__ = [
    "User", "Session",
    "Team", "TeamMember", "Invite",
    "Role", "Permission", "RolePermission", "UserRole",
    "App", "AppInstall",
    "AuditLog", "ApiKey",
    "SecurityAuditEntry", "SecurityAuditHead",
    "SecurityAlertCursor", "SecurityAlertGroup",
    "License", "Product", "Download",
    "AppVersion",
    "WebhookEndpoint", "WebhookDelivery", "WebhookQueueItem", "ProcessedWebhookEvent", "DownloadLinkNonce", 
    "AccessRule", "AccessBan", "AccessLog",
    "SAMLConfiguration",
    "MFADevice", "MFARecoveryCode",
    "OIDCClient", "OIDCAuthorizationCode", "OIDCClientSecret",
    "FeatureFlagModel", "FeatureFlagOverride",
    "ApiRequest",
    "SocialLink",
    "EmailChangeRequest",
    "DomainIdpMapping",
    "Organization", "OrganizationDomain",
    "OidcConsentGrant",
    "Entitlement", "UserEntitlementOverride",
    "BackupRecord", "ReadReplica", "AuditRetentionPolicy", "AuditLogArchive",
    "ConsentType", "UserConsent",
    "MailDeliveryJob", "MailDeliveryAttempt",
    "ContactMessageDB", 
    "Entity",
    "DeviceAuthGrant",
    "GuestSession",
    "MagicLinkToken",
    "EmailOTPCode",
    "RuntimeConfig",
    "LicenseMachine", "LaunchOfferClaim", "Feedback", "DownloadEntitlement",
    "KeepObject", "KeepSyncDelta", "KeepSyncCursor", "KeepSearchDoc",
    "EnterpriseConnection", "LdapDirectoryConfig", "ScimGroup",
    "ExperimentModel", "ExperimentAssignment", "ExperimentEvent",
    "AuditStreamTarget", "DataProcessingAgreement", "DataProcessingAgreementAcceptance",
    "ComplianceStatus",
    "UsedResetToken",
    "MagicLinkUsedJti",
    "ExecuteIdempotencyKey",
]
