import { MailShellHydrator } from "@/components/MailShellHydrator";
import { getReadPanePageData } from "@/lib/mail/server";

export const dynamic = "force-dynamic";

type EmailPageProps = {
  params: Promise<{ mailboxId: string; emailId: string }>;
};

export default async function EmailPage(props: EmailPageProps) {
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
