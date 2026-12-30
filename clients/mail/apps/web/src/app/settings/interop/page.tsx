import { SettingsInfoPage } from "@/components/SettingsInfoPage";
import { MAIL_SERVER_HOST } from "@/lib/config/site";

export default function InteropSettingsPage() {
  return (
    <SettingsInfoPage
      title="Interoperability"
      intro="Use any standard mail or calendar app with your Bastionary account. Most apps set themselves up from your address alone."
      sections={[
        {
          heading: "Mail apps",
          body: (
            <>
              <p>IMAP: {MAIL_SERVER_HOST}, port 993, SSL/TLS.</p>
              <p>SMTP: {MAIL_SERVER_HOST}, port 587, STARTTLS.</p>
              <p>JMAP: {MAIL_SERVER_HOST}, port 443.</p>
              <p>Thunderbird and other apps that read autoconfig fill these in for you.</p>
            </>
          ),
        },
        {
          heading: "Calendars",
          body: (
            <>
              <p>CalDAV: https://{MAIL_SERVER_HOST}/dav/ (apps find it from {MAIL_SERVER_HOST} alone).</p>
              <p>Sign in with your email address and an app password from Calendar sync.</p>
            </>
          ),
          link: { href: "/settings/calendar-sync", label: "Make an app password" },
        },
      ]}
    />
  );
}
