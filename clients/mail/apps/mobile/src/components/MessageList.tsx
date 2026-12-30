import { FlatList, Pressable, StyleSheet, Text, View } from "react-native";
import type { Email, Mailbox } from "@bastionary-mail/core";
import { SwipeRow } from "./SwipeRow";

function formatRelativeDate(value: string | null): string {
  if (!value) {
    return "";
  }

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

function unread(email: Email): boolean {
  return email.keywords.$seen !== true;
}

function mailboxLabel(selectedMailboxId: string | null, mailboxes: Mailbox[]): string {
  if (!selectedMailboxId) {
    return "Inbox";
  }

  return mailboxes.find((candidate) => candidate.id === selectedMailboxId)?.name ?? "Mailbox";
}

interface MessageListProps {
  mailboxes: Mailbox[];
  mailboxId: string | null;
  messages: Email[];
  total: number;
  selectedEmailId?: string | null;
  loadingMore?: boolean;
  onSelect: (email: Email) => void;
  onArchive: (email: Email) => void;
  onSnooze: (email: Email) => void;
  onDelete: (email: Email) => void;
  onEndReached?: () => void;
}

export function MessageList({
  mailboxes,
  mailboxId,
  messages,
  total,
  selectedEmailId,
  loadingMore = false,
  onSelect,
  onArchive,
  onSnooze,
  onDelete,
  onEndReached,
}: MessageListProps) {
  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.eyebrow}>Mailbox</Text>
        <Text style={styles.title}>{mailboxLabel(mailboxId, mailboxes)}</Text>
        <Text style={styles.subtitle}>{total} messages</Text>
      </View>
      <FlatList
        data={messages}
        keyExtractor={(item) => item.id}
        contentContainerStyle={messages.length === 0 ? styles.emptyContent : styles.listContent}
        onEndReachedThreshold={0.65}
        onEndReached={onEndReached}
        ListEmptyComponent={
          <View style={styles.emptyState}>
            <Text style={styles.emptyText}>{mailboxId ? "No messages in this mailbox yet." : "Select a folder to load mail."}</Text>
          </View>
        }
        ListFooterComponent={loadingMore ? <Text style={styles.loadingText}>Loading more…</Text> : undefined}
        renderItem={({ item }) => {
          const from = item.from?.[0]?.name || item.from?.[0]?.email || "Unknown sender";
          const isSelected = selectedEmailId === item.id;
          const isUnread = unread(item);

          return (
            <SwipeRow onArchive={() => onArchive(item)} onSnooze={() => onSnooze(item)} onDelete={() => onDelete(item)}>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={[from, item.subject || "(No subject)", isUnread ? "Unread" : "Read"].join(", ")}
                accessibilityState={{ selected: isSelected }}
                style={[styles.row, isSelected ? styles.rowSelected : undefined]}
                onPress={() => onSelect(item)}
              >
                <View style={styles.rowTop}>
                  <View style={styles.rowMain}>
                    <Text numberOfLines={1} style={[styles.from, isUnread ? styles.fromUnread : undefined]}>
                      {from}
                    </Text>
                    <Text numberOfLines={1} style={[styles.subject, isUnread ? styles.subjectUnread : undefined]}>
                      {item.subject || "(No subject)"}
                    </Text>
                  </View>
                  <View style={styles.rowMeta}>
                    <Text style={styles.timestamp}>{formatRelativeDate(item.receivedAt)}</Text>
                    <Text style={styles.attachment}>{isUnread ? "Unread" : ""}</Text>
                    <Text style={styles.attachment}>{item.hasAttachment ? "Attachment" : ""}</Text>
                  </View>
                </View>
                <Text numberOfLines={2} style={styles.preview}>
                  {item.preview || "No preview available."}
                </Text>
              </Pressable>
            </SwipeRow>
          );
        }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#09111d",
    borderRightWidth: 1,
    borderRightColor: "rgba(120, 144, 168, 0.18)",
  },
  header: {
    borderBottomWidth: 1,
    borderBottomColor: "rgba(120, 144, 168, 0.18)",
    paddingHorizontal: 20,
    paddingVertical: 16,
  },
  eyebrow: {
    color: "#8ea3b8",
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1.4,
    textTransform: "uppercase",
  },
  title: {
    color: "#f8fafc",
    fontSize: 22,
    fontWeight: "700",
    marginTop: 6,
  },
  subtitle: {
    color: "#8ea3b8",
    fontSize: 13,
    marginTop: 4,
  },
  listContent: {
    paddingHorizontal: 12,
    paddingVertical: 10,
    gap: 2,
  },
  emptyContent: {
    flexGrow: 1,
  },
  emptyState: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 24,
  },
  emptyText: {
    color: "#8ea3b8",
    fontSize: 14,
    textAlign: "center",
  },
  row: {
    backgroundColor: "rgba(143, 210, 255, 0.05)",
    borderRadius: 22,
    borderWidth: 1,
    borderColor: "transparent",
    marginVertical: 6,
    paddingHorizontal: 16,
    paddingVertical: 14,
  },
  rowSelected: {
    backgroundColor: "rgba(91, 180, 255, 0.14)",
    borderColor: "rgba(91, 180, 255, 0.26)",
  },
  rowTop: {
    flexDirection: "row",
    gap: 12,
    justifyContent: "space-between",
  },
  rowMain: {
    flex: 1,
    minWidth: 0,
  },
  from: {
    color: "#8ea3b8",
    fontSize: 13,
  },
  fromUnread: {
    color: "#f8fafc",
    fontWeight: "700",
  },
  subject: {
    color: "#dbe6f2",
    fontSize: 15,
    marginTop: 3,
  },
  subjectUnread: {
    color: "#f8fafc",
    fontWeight: "700",
  },
  rowMeta: {
    alignItems: "flex-end",
    flexShrink: 0,
  },
  timestamp: {
    color: "#8ea3b8",
    fontSize: 12,
  },
  attachment: {
    color: "#8ea3b8",
    fontSize: 11,
    marginTop: 4,
  },
  preview: {
    color: "#8ea3b8",
    fontSize: 13,
    lineHeight: 19,
    marginTop: 10,
  },
  loadingText: {
    color: "#8ea3b8",
    fontSize: 12,
    fontWeight: "700",
    letterSpacing: 1.3,
    paddingBottom: 18,
    paddingTop: 8,
    textAlign: "center",
    textTransform: "uppercase",
  },
});
