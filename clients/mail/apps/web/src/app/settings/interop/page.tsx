import { SettingsInfoPage } from "@/components/SettingsInfoPage";
import { MAIL_SERVER_HOST, MAIL_SITE_URL } from "@/lib/config/site";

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
          body: <p>CalDAV: {MAIL_SITE_URL}/api/caldav/</p>,
        },
      ]}
    />
  );
}
