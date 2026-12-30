import { SettingsInfoPage } from "@/components/SettingsInfoPage";

export default function CryptoSettingsPage() {
  return (
    <SettingsInfoPage
      title="Encryption"
      intro="Mail travels over TLS between your browser, this client and your mail server. End-to-end OpenPGP is available when your server operator installs it."
      sections={[
        {
          heading: "In transit",
          body: (
            <p>
              The web client, JMAP, IMAP and SMTP all use TLS. Encryption at rest is set by whoever runs
              your mail server.
            </p>
          ),
        },
        {
          heading: "OpenPGP",
          body: (
            <p>
              The server-side OpenPGP service can list keys and encrypt, decrypt, sign, verify and export
              messages. It answers only when the operator has installed OpenPGP on the mail host; until
              then encryption requests return a clear &quot;not installed&quot; error.
            </p>
          ),
        },
      ]}
    />
  );
}
