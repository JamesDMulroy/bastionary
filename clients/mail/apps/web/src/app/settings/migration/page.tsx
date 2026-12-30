import { SettingsInfoPage } from "@/components/SettingsInfoPage";

export default function MigrationSettingsPage() {
  return (
    <SettingsInfoPage
      title="Data Migration"
      intro="Your mail is stored in open formats on a server you control, so moving in or out uses standard tools."
      sections={[
        {
          heading: "Bring mail in",
          body: (
            <p>
              Add both your old account and this one to a desktop app such as Thunderbird over IMAP, then
              drag folders across. Server operators can also run imapsync between hosts.
            </p>
          ),
        },
        {
          heading: "Take your data out",
          body: (
            <p>
              Download a copy of what this client holds about you from Privacy settings. Your messages
              stay reachable over IMAP and JMAP for any app you choose.
            </p>
          ),
          link: { href: "/settings/privacy", label: "Open Privacy settings" },
        },
      ]}
    />
  );
}
