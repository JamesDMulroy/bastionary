import { SettingsInfoPage } from "@/components/SettingsInfoPage";
import { bastionaryOrigin } from "@/lib/config/site";

export default function AccessSettingsPage() {
  const origin = bastionaryOrigin();
  return (
    <SettingsInfoPage
      title="Access"
      intro="You sign in to mail with your Bastionary account. Your password, two-factor methods, passkeys and sessions are kept by your Bastionary server, not by this mail client."
      sections={[
        {
          heading: "Sign-in, two-factor and sessions",
          body: (
            <p>
              Change your password, add or remove two-factor methods and passkeys, and sign out other
              devices on your Bastionary server.
            </p>
          ),
          link: origin ? { href: origin, label: "Open your Bastionary server" } : undefined,
        },
        {
          heading: "This browser",
          body: (
            <form action="/api/auth/logout" method="post">
              <p>Signing out here ends this browser's mail session only.</p>
              <button
                type="submit"
                className="mt-3 rounded-full border border-[var(--bm-border)] px-4 py-2 font-medium text-[var(--bm-fg)]"
              >
                Sign out of mail
              </button>
            </form>
          ),
        },
      ]}
    />
  );
}
