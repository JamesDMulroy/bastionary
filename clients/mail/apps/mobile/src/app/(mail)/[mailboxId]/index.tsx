import { useEffect, useState } from "react";
import { ActivityIndicator, Alert, Pressable, StyleSheet, Text, View, useWindowDimensions } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import type { Email } from "@bastionary-mail/core";
import { FolderRail } from "@/components/FolderRail";
import { MessageList } from "@/components/MessageList";
import { ReadPane } from "@/components/ReadPane";
import {
  archiveEmail,
  loadMailboxMessagesPageData,
  snoozeEmail,
  trashEmail,
  type MailboxMessagesPageData,
} from "@/lib/jmap-client";

function mergeMailboxPage(
  current: MailboxMessagesPageData | null,
  request: MailboxMessagesPageData,
  next: MailboxMessagesPageData,
): MailboxMessagesPageData | null {
  if (!current ||
    current.accountId !== request.accountId || current.mailboxId !== request.mailboxId ||
    current.nextPosition !== request.nextPosition ||
    next.accountId !== request.accountId || next.mailboxId !== request.mailboxId) {
    return current;
  }

  const seen = new Set<string>();
  const messages = [...current.messages, ...next.messages].filter(({ id }) => {
    if (seen.has(id)) return false;
    seen.add(id);
    return true;
  });
  const nextPosition = next.nextPosition !== null && request.nextPosition !== null &&
    next.nextPosition > request.nextPosition ? next.nextPosition : null;
  return { ...current, messages, nextPosition, total: next.total };
}

export default function MailboxScreen() {
  const router = useRouter();
  const { mailboxId } = useLocalSearchParams<{ mailboxId: string }>();
  const { width } = useWindowDimensions();
  const [data, setData] = useState<MailboxMessagesPageData | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!mailboxId) {
      return;
    }

    let active = true;

    async function load() {
      try {
        setLoading(true);
        setError(null);
        const next = await loadMailboxMessagesPageData(mailboxId);
        if (active) {
          setData(next);
        }
      } catch (loadError) {
        if (active) {
          setError(loadError instanceof Error ? loadError.message : "Unable to load mailbox messages.");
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
  }, [mailboxId]);

  async function handleMailboxAction(email: Email, kind: "archive" | "snooze" | "delete") {
    if (!data) {
      return;
    }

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
            }
          : current,
      );
    } catch (actionError) {
      Alert.alert("Mailbox action failed", actionError instanceof Error ? actionError.message : "Unable to update this message.");
    }
  }

  async function loadMore() {
    if (!data?.mailboxId || data.nextPosition === null || loadingMore) {
      return;
    }

    try {
      setLoadingMore(true);
      const next = await loadMailboxMessagesPageData(data.mailboxId, data.nextPosition);
      setData((current) => mergeMailboxPage(current, data, next));
    } catch (loadError) {
      Alert.alert("Unable to load more", loadError instanceof Error ? loadError.message : "Unable to load more messages.");
    } finally {
      setLoadingMore(false);
    }
  }

  const showFolderRail = width >= 820;
  const showReadPreview = width >= 1180;

  return (
    <View style={styles.screen}>
      <View style={styles.shell}>
        {showFolderRail && data ? (
          <FolderRail mailboxes={data.mailboxes} selectedMailboxId={mailboxId} onSelect={(mailbox) => router.replace(`/${mailbox.id}`)} />
        ) : null}
        <View style={styles.mainColumn}>
          {!showFolderRail && data ? (
            <FolderRail
              compact
              mailboxes={data.mailboxes}
              selectedMailboxId={mailboxId}
              onSelect={(mailbox) => router.replace(`/${mailbox.id}`)}
            />
          ) : null}
          {loading ? (
            <View style={styles.center}>
              <ActivityIndicator color="#79b9ff" size="large" />
            </View>
          ) : error || !data ? (
            <View style={styles.errorCard}>
              <Text style={styles.errorText}>{error ?? "Mailbox not found."}</Text>
            </View>
          ) : (
            <View style={styles.content}>
              <View style={styles.messagePane}>
                <MessageList
                  mailboxes={data.mailboxes}
                  mailboxId={data.mailboxId}
                  messages={data.messages}
                  total={data.total}
                  loadingMore={loadingMore}
                  onEndReached={() => void loadMore()}
                  onSelect={(email) => router.push(`/${data.mailboxId}/${email.id}`)}
                  onArchive={(email) => void handleMailboxAction(email, "archive")}
                  onSnooze={(email) => void handleMailboxAction(email, "snooze")}
                  onDelete={(email) => void handleMailboxAction(email, "delete")}
                />
              </View>
              {showReadPreview ? (
                <View style={styles.readPane}>
                  <ReadPane email={null} />
                </View>
              ) : (
                <Pressable style={styles.hintCard} onPress={() => router.push("/")}>
                  <Text style={styles.hintTitle}>Browse another folder</Text>
                  <Text style={styles.hintCopy}>Open a message from the list or jump back to the folder-first native home.</Text>
                </Pressable>
              )}
            </View>
          )}
        </View>
      </View>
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
  mainColumn: {
    flex: 1,
  },
  center: {
    alignItems: "center",
    flex: 1,
    justifyContent: "center",
  },
  content: {
    flex: 1,
    flexDirection: "row",
  },
  messagePane: {
    flex: 1,
    minWidth: 0,
  },
  readPane: {
    flex: 1.05,
    minWidth: 0,
  },
  errorCard: {
    margin: 20,
    backgroundColor: "rgba(9, 18, 31, 0.8)",
    borderRadius: 24,
    padding: 18,
  },
  errorText: {
    color: "#fb7185",
    fontSize: 14,
    lineHeight: 20,
  },
  hintCard: {
    backgroundColor: "rgba(9, 18, 31, 0.8)",
    borderColor: "rgba(120, 144, 168, 0.18)",
    borderRadius: 24,
    borderWidth: 1,
    justifyContent: "center",
    margin: 20,
    padding: 22,
  },
  hintTitle: {
    color: "#f8fafc",
    fontSize: 22,
    fontWeight: "700",
  },
  hintCopy: {
    color: "#8ea3b8",
    fontSize: 15,
    lineHeight: 22,
    marginTop: 10,
  },
});
