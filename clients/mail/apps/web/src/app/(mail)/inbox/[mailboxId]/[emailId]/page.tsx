import { MailShellHydrator } from "@/components/MailShellHydrator";
import { getReadPanePageData } from "@/lib/mail/server";

export const dynamic = "force-dynamic";

export default async function EmailPage(props: PageProps<"/inbox/[mailboxId]/[emailId]">) {
  const { mailboxId, emailId } = await props.params;
  const { accountId, mailboxes, messages, nextPosition, total, email } = await getReadPanePageData(
    mailboxId,
    emailId,
  );

  return (
    <MailShellHydrator
      accountId={accountId}
      mailboxes={mailboxes}
      selectedMailboxId={mailboxId}
      messages={messages}
      nextPosition={nextPosition}
      total={total}
      currentEmail={email}
    />
  );
}
