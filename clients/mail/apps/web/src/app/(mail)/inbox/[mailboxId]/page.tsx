import { MailShellHydrator } from "@/components/MailShellHydrator";
import { getMailboxMessagesPageData } from "@/lib/mail/server";

export const dynamic = "force-dynamic";

type MailboxPageProps = {
  params: Promise<{ mailboxId: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
};

export default async function MailboxPage(props: MailboxPageProps) {
  const { mailboxId } = await props.params;
  const query = await props.searchParams;
  const positionParam = query.cursor;
  const position = typeof positionParam === "string" ? Number.parseInt(positionParam, 10) : 0;

  const { accountId, mailboxes, messages, nextPosition, total } = await getMailboxMessagesPageData(
    mailboxId,
    Number.isFinite(position) ? position : 0,
  );

  return (
    <MailShellHydrator
      accountId={accountId}
      mailboxes={mailboxes}
      selectedMailboxId={mailboxId}
      messages={messages}
      nextPosition={nextPosition}
      total={total}
      currentEmail={null}
    />
  );
}
