import { getMailboxPageData } from "@/lib/mail/server";
import { redirect } from "next/navigation";

export const dynamic = "force-dynamic";

export default async function InboxPage() {
  const { mailboxes } = await getMailboxPageData();
  const inbox = mailboxes.find((mailbox) => mailbox.role === "inbox") ?? mailboxes[0] ?? null;
  if (inbox) {
    redirect(`/inbox/${inbox.id}`);
  }
  // No mailboxes at all — render nothing meaningful; error.tsx handles thrown errors above.
  redirect("/inbox/empty");
}
