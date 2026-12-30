import type { NextRequest } from "next/server";
import { MAIL_DEFAULT_DOMAIN, MAIL_SERVER_HOST } from "@/lib/config/site";
import { NextResponse } from "next/server";

/**
 * Mail client autodiscovery endpoint (RFC 6186 / Mozilla autoconfig protocol).
 * Serves autoconfig.xml for mail domain discovery.
 *
 * Standards-compliant desktop and mobile mail clients use this to auto-configure:
 * - JMAP endpoint (primary)
 * - IMAP/SMTP fallback (for legacy clients)
 * - Domain: the configured mail server host
 * - Port configuration and TLS settings
 *
 * Request: GET https://mail.example.com/.well-known/autoconfig.xml?emailaddress=user@example.com
 * Response: XML document describing mail server configuration
 *
 * SRV RECORD AUTODISCOVERY (RFC 6186 § 3.1):
 * When autoconfig.xml is unavailable, clients fall back to DNS SRV records:
 *   _jmap._tcp.example.com    SRV record pointing to mail.example.com:443
 *   _imaps._tcp.example.com   SRV record pointing to mail.example.com:993
 *   _submission._tcp.example.com SRV record pointing to mail.example.com:587
 *
 * These are owned-side DNS tasks (see audit ledger INFRA-AUTODISCOVER-1).
 * This endpoint provides the primary autodiscovery path; SRV records are fallback.
 */
/**
 * Derives a safe domain string from a client-supplied email address.
 * Restricts the value to the RFC 1123 hostname charset so it can be embedded
 * in the XML response with no metacharacter-injection risk.
 */
function safeDomain(emailAddress: string | null): string {
  const raw = emailAddress?.split("@")[1]?.toLowerCase() ?? "";
  const cleaned = raw.replace(/[^a-z0-9.-]/g, "");
  return cleaned.length > 0 ? cleaned : MAIL_DEFAULT_DOMAIN;
}

export async function GET(request: NextRequest) {
  const emailAddress = request.nextUrl.searchParams.get("emailaddress");

  // Extract domain from the email address if provided; default to the configured mail domain.
  // The value is reflected into the XML response, so restrict it to the RFC 1123
  // hostname charset ([a-z0-9.-]) — this both validates the input and guarantees
  // no XML metacharacters can be injected, so no further escaping is required.
  const domain = safeDomain(emailAddress);

  // Per RFC 6186, respond with generic autodiscovery config.
  // In production, this could be enhanced to detect per-domain JMAP endpoints
  // if supporting custom domains (Phase 5).
  const autoconfig = `<?xml version="1.0" encoding="UTF-8"?>
<clientConfig version="1.1">
  <domain>${domain}</domain>

  <!-- JMAP (primary protocol) -->
  <jmap>
    <hostname>${MAIL_SERVER_HOST}</hostname>
    <port>443</port>
    <socketType>SSL</socketType>
    <authentication>OAuth2</authentication>
    <authentication>plain</authentication>
    <username>%EMAILADDRESS%</username>
  </jmap>

  <!-- IMAP fallback for legacy clients -->
  <incomingServer type="imap">
    <hostname>${MAIL_SERVER_HOST}</hostname>
    <port>993</port>
    <socketType>SSL</socketType>
    <username>%EMAILADDRESS%</username>
    <authentication>plain</authentication>
  </incomingServer>

  <!-- SMTP for sending -->
  <outgoingServer type="smtp">
    <hostname>${MAIL_SERVER_HOST}</hostname>
    <port>587</port>
    <socketType>STARTTLS</socketType>
    <username>%EMAILADDRESS%</username>
    <authentication>plain</authentication>
  </outgoingServer>

  <!-- Shortname displayed in client UI -->
  <shortName>Bastionary Mail</shortName>
</clientConfig>`;

  return new NextResponse(autoconfig, {
    status: 200,
    headers: {
      "Content-Type": "application/xml; charset=UTF-8",
      "Cache-Control": "public, max-age=3600", // Cache for 1 hour
      "X-Content-Type-Options": "nosniff",
    },
  });
}
