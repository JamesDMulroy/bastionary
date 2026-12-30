import { MAIL_SERVER_HOST } from "@/lib/config/site";
import { AppPasswords } from "./AppPasswords";

export default function CalendarSyncSettingsPage() {
  return (
    <div className="mx-auto w-full max-w-3xl">
      <header>
        <h1 className="text-3xl font-semibold tracking-[-0.02em] text-[var(--bm-fg)]">Calendar sync</h1>
        <p className="mt-2 max-w-2xl text-sm text-[var(--bm-fg-muted)] sm:text-base">
          Keep your Bastionary calendars in step with your phone and desktop apps: Apple Calendar on iPhone
          and Mac, Thunderbird, DAVx5 on Android, and any other CalDAV app. Each device signs in with its own
          app password, so you can cut off one device without touching the rest.
        </p>
      </header>
      <section className="mt-10 rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-6 text-sm text-[var(--bm-fg)]">
        <h2 className="text-base font-semibold">Set up a device</h2>
        <ol className="mt-3 list-decimal space-y-1.5 pl-5 text-[var(--bm-fg-muted)]">
          <li>Make an app password below and copy it.</li>
          <li>In the app, add a CalDAV account.</li>
          <li>
            Server: <code className="text-[var(--bm-fg)]">https://{MAIL_SERVER_HOST}/dav/</code> (most apps
            find it from <code className="text-[var(--bm-fg)]">{MAIL_SERVER_HOST}</code> alone).
          </li>
          <li>User name: your full email address. Password: the app password.</li>
        </ol>
      </section>
      <AppPasswords />
    </div>
  );
}
