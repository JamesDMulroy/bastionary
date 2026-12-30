import { useEffect, useState } from "react";
import { ActivityIndicator, Alert, StyleSheet, View, useWindowDimensions } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import type { Email } from "@bastionary-mail/core";
import { FolderRail } from "@/components/FolderRail";
import { MessageList } from "@/components/MessageList";
import { ReadPane } from "@/components/ReadPane";
import {
  archiveEmail,
  loadReadPanePageData,
  snoozeEmail,
  trashEmail,
  type ReadPanePageData,
} from "@/lib/jmap-client";

export default function EmailScreen() {
  const router = useRouter();
  const { mailboxId, emailId } = useLocalSearchParams<{ mailboxId: string; emailId: string }>();
  const { width } = useWindowDimensions();
  const [data, setData] = useState<ReadPanePageData | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    if (!mailboxId || !emailId) {
      return;
    }

    let active = true;

    async function load() {
      try {
        setLoading(true);
        setActionError(null);
        const next = await loadReadPanePageData(mailboxId, emailId);
        if (active) {
          setData(next);
        }
      } catch (loadError) {
        if (active) {
          setActionError(loadError instanceof Error ? loadError.message : "Unable to load this message.");
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void load();

    return () => {
      active = false;
    };
  }, [emailId, mailboxId]);

  async function performMailboxAction(email: Email, kind: "archive" | "snooze" | "delete") {
    if (!data) {
      return;
    }

    setActionError(null);

    try {
      if (kind === "archive") {
        await archiveEmail(data.accountId, email, data.mailboxes);
      } else if (kind === "snooze") {
        await snoozeEmail(data.accountId, email, data.mailboxes);
      } else {
        await trashEmail(data.accountId, email, data.mailboxes);
      }

      setData((current) =>
        current
          ? {
              ...current,
              messages: current.messages.filter((candidate) => candidate.id !== email.id),
              total: Math.max(0, current.total - 1),
              email: null,
            }
          : current,
      );
      router.replace(`/${data.mailboxId}`);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unable to update this message.";
      setActionError(message);
      Alert.alert("Mailbox action failed", message);
    }
  }

  const showFolderRail = width >= 980;
  const showMessageList = width >= 760;

  return (
    <View style={styles.screen}>
      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator color="#79b9ff" size="large" />
        </View>
      ) : data ? (
        <View style={styles.shell}>
          {showFolderRail ? (
            <FolderRail mailboxes={data.mailboxes} selectedMailboxId={mailboxId} onSelect={(mailbox) => router.replace(`/${mailbox.id}`)} />
          ) : null}
          {showMessageList ? (
            <View style={styles.messagePane}>
              {!showFolderRail ? (
                <FolderRail
                  compact
                  mailboxes={data.mailboxes}
                  selectedMailboxId={mailboxId}
                  onSelect={(mailbox) => router.replace(`/${mailbox.id}`)}
                />
              ) : null}
              <MessageList
                mailboxes={data.mailboxes}
                mailboxId={data.mailboxId}
                messages={data.messages}
                selectedEmailId={emailId}
                total={data.total}
                onSelect={(email) => router.replace(`/${data.mailboxId}/${email.id}`)}
                onArchive={(email) => void performMailboxAction(email, "archive")}
                onSnooze={(email) => void performMailboxAction(email, "snooze")}
                onDelete={(email) => void performMailboxAction(email, "delete")}
              />
            </View>
          ) : null}
          <View style={styles.readPane}>
            <ReadPane
              actionError={actionError}
              email={data.email}
              onArchive={data.email ? () => void performMailboxAction(data.email as Email, "archive") : undefined}
              onSnooze={data.email ? () => void performMailboxAction(data.email as Email, "snooze") : undefined}
              onDelete={data.email ? () => void performMailboxAction(data.email as Email, "delete") : undefined}
            />
          </View>
        </View>
      ) : (
        <View style={styles.readPane}>
          <ReadPane email={null} actionError={actionError} />
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    backgroundColor: "#07111f",
    flex: 1,
  },
  shell: {
    flex: 1,
    flexDirection: "row",
  },
  center: {
    alignItems: "center",
    flex: 1,
    justifyContent: "center",
  },
  messagePane: {
    flex: 0.95,
    minWidth: 0,
  },
  readPane: {
    flex: 1.15,
    minWidth: 0,
  },
});
