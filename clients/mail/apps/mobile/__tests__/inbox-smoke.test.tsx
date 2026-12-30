import React from "react";
import { render, fireEvent } from "@testing-library/react-native";
import type { Email, Mailbox } from "@bastionary-mail/core";
import { MessageList } from "../src/components/MessageList";

const mailbox = {
  id: "mb1",
  name: "Inbox",
  parentId: null,
  role: "inbox",
  sortOrder: 0,
  totalEmails: 1,
  unreadEmails: 1,
  totalThreads: 1,
  unreadThreads: 1,
  isSubscribed: true,
  myRights: {} as never,
} as Mailbox;

const email = {
  id: "e1",
  threadId: "t1",
  keywords: {},
  receivedAt: "2026-05-16T10:00:00Z",
  from: [{ name: "Ada Lovelace", email: "ada@example.com" }],
  subject: "Quarterly report",
  preview: "Here is the quarterly summary you asked for.",
  hasAttachment: false,
} as Email;

const noop = () => {};

describe("MessageList smoke test", () => {
  it("renders the inbox message list", () => {
    const { getByText } = render(
      <MessageList
        mailboxes={[mailbox]}
        mailboxId="mb1"
        messages={[email]}
        total={1}
        onSelect={noop}
        onArchive={noop}
        onSnooze={noop}
        onDelete={noop}
      />,
    );
    expect(getByText("Ada Lovelace")).toBeTruthy();
    expect(getByText("Quarterly report")).toBeTruthy();
    expect(getByText("1 messages")).toBeTruthy();
  });

  it("fires onSelect when a message row is pressed", () => {
    const onSelect = jest.fn();
    const { getByText } = render(
      <MessageList
        mailboxes={[mailbox]}
        mailboxId="mb1"
        messages={[email]}
        total={1}
        onSelect={onSelect}
        onArchive={noop}
        onSnooze={noop}
        onDelete={noop}
      />,
    );
    fireEvent.press(getByText("Quarterly report"));
    expect(onSelect).toHaveBeenCalledWith(email);
  });

  it("shows the empty state when there are no messages", () => {
    const { getByText } = render(
      <MessageList
        mailboxes={[mailbox]}
        mailboxId="mb1"
        messages={[]}
        total={0}
        onSelect={noop}
        onArchive={noop}
        onSnooze={noop}
        onDelete={noop}
      />,
    );
    expect(getByText("No messages in this mailbox yet.")).toBeTruthy();
  });
});
