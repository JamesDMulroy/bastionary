import { Linking, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import type { Email, EmailAddress } from "@bastionary-mail/core";

function formatAddresses(addresses: EmailAddress[] | null | undefined): string {
  return (addresses ?? [])
    .map((address) => (address.name ? `${address.name} <${address.email}>` : address.email))
    .join(", ");
}

function formatTimestamp(value: string | null): string {
  if (!value) {
    return "—";
  }

  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function subjectPrefix(prefix: string, subject: string | null): string {
  if (!subject) {
    return prefix;
  }

  return subject.toLowerCase().startsWith(prefix.toLowerCase()) ? subject : `${prefix} ${subject}`;
}

function htmlToText(value: string): string {
  return value
    .replace(/<style[\s\S]*?<\/style>/gi, "")
    .replace(/<script[\s\S]*?<\/script>/gi, "")
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/<\/(p|div|li|tr|h[1-6])>/gi, "\n")
    .replace(/<[^>]+>/g, "")
    .replace(/&nbsp;/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function resolveBodyText(email: Email | null): string {
  if (!email) {
    return "";
  }

  for (const part of email.htmlBody ?? []) {
    const html = part.partId ? email.bodyValues[part.partId]?.value : undefined;
    if (!html) continue;
    const richText = htmlToText(html);
    if (richText) return richText;
  }

  const textPart = email.textBody?.find((part) => part.partId && email.bodyValues[part.partId]?.value?.trim());
  if (textPart?.partId) {
    return email.bodyValues[textPart.partId]?.value ?? "";
  }

  return email.preview ?? "";
}

async function openComposer(email: Email, mode: "reply" | "replyAll" | "forward") {
  const recipients =
    mode === "forward"
      ? ""
      : mode === "replyAll"
        ? [...(email.replyTo ?? email.from ?? []), ...(email.to ?? [])]
            .map((address) => address.email)
            .filter((value, index, array) => array.indexOf(value) === index)
            .join(",")
        : (email.replyTo?.[0]?.email ?? email.from?.[0]?.email ?? "");

  const subject = mode === "forward" ? subjectPrefix("Fwd:", email.subject) : subjectPrefix("Re:", email.subject);
  const body =
    mode === "forward"
      ? `\n\n---------- Forwarded message ----------\nFrom: ${formatAddresses(email.from)}\nSubject: ${email.subject ?? "(No subject)"}\n\n${email.preview ?? ""}`
      : `\n\nOn ${formatTimestamp(email.receivedAt)}, ${formatAddresses(email.from)} wrote:\n> ${(email.preview ?? "").replaceAll("\n", "\n> ")}`;

  const params = new URLSearchParams({
    subject,
    body,
  });
  await Linking.openURL(`mailto:${recipients}?${params.toString()}`);
}

interface ReadPaneProps {
  email: Email | null;
  actionError?: string | null;
  busy?: boolean;
  onArchive?: () => void;
  onSnooze?: () => void;
  onDelete?: () => void;
}

export function ReadPane({ email, actionError, busy = false, onArchive, onSnooze, onDelete }: ReadPaneProps) {
  if (!email) {
    return (
      <View style={styles.emptyState}>
        <Text style={styles.eyebrow}>Read Pane</Text>
        <Text style={styles.emptyTitle}>Select a message</Text>
        <Text style={styles.emptyCopy}>
          Preview the full email, inspect metadata, and archive or delete mail without leaving the native app shell.
        </Text>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.header}>
        <View style={styles.headerText}>
          <Text style={styles.eyebrow}>Message</Text>
          <Text style={styles.title}>{email.subject || "(No subject)"}</Text>
          <Text style={styles.metaLine}>From {formatAddresses(email.from)}</Text>
          <Text style={styles.metaLine}>To {formatAddresses(email.to)}</Text>
        </View>
        <View style={styles.actions}>
          <Pressable style={styles.secondaryButton} onPress={() => void openComposer(email, "reply")}>
            <Text style={styles.secondaryButtonText}>Reply</Text>
          </Pressable>
          <Pressable style={styles.secondaryButton} onPress={() => void openComposer(email, "replyAll")}>
            <Text style={styles.secondaryButtonText}>Reply all</Text>
          </Pressable>
          <Pressable style={styles.secondaryButton} onPress={() => void openComposer(email, "forward")}>
            <Text style={styles.secondaryButtonText}>Forward</Text>
          </Pressable>
          <Pressable disabled={busy || !onArchive} style={styles.archiveButton} onPress={onArchive}>
            <Text style={styles.primaryButtonText}>Archive</Text>
          </Pressable>
          <Pressable disabled={busy || !onSnooze} style={styles.snoozeButton} onPress={onSnooze}>
            <Text style={styles.primaryButtonText}>Snooze</Text>
          </Pressable>
          <Pressable disabled={busy || !onDelete} style={styles.deleteButton} onPress={onDelete}>
            <Text style={styles.primaryButtonText}>Delete</Text>
          </Pressable>
        </View>
        {actionError ? <Text style={styles.errorText}>{actionError}</Text> : null}
      </View>
      <View style={styles.bodyLayout}>
        <View style={styles.bodyCard}>
          <Text style={styles.bodyText}>{resolveBodyText(email) || "No body content was returned for this message."}</Text>
        </View>
        <View style={styles.sidebar}>
          <View style={styles.sidebarCard}>
            <Text style={styles.sidebarTitle}>Metadata</Text>
            <Text style={styles.sidebarLabel}>Received</Text>
            <Text style={styles.sidebarValue}>{formatTimestamp(email.receivedAt)}</Text>
            <Text style={styles.sidebarLabel}>Sent</Text>
            <Text style={styles.sidebarValue}>{formatTimestamp(email.sentAt)}</Text>
            <Text style={styles.sidebarLabel}>Cc</Text>
            <Text style={styles.sidebarValue}>{formatAddresses(email.cc) || "—"}</Text>
            <Text style={styles.sidebarLabel}>Reply-To</Text>
            <Text style={styles.sidebarValue}>{formatAddresses(email.replyTo) || "—"}</Text>
          </View>
          <View style={styles.sidebarCard}>
            <Text style={styles.sidebarTitle}>Attachments</Text>
            {(email.attachments ?? []).length === 0 ? (
              <Text style={styles.sidebarMuted}>No attachments.</Text>
            ) : (
              email.attachments?.map((attachment) => (
                <View
                  key={attachment.partId ?? attachment.blobId ?? attachment.name ?? attachment.type}
                  style={styles.attachmentCard}
                >
                  <Text style={styles.attachmentName}>{attachment.name ?? "Attachment"}</Text>
                  <Text style={styles.sidebarMuted}>
                    {attachment.type} • {Math.max(1, Math.round(attachment.size / 1024))} KB
                  </Text>
                </View>
              ))
            )}
          </View>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "rgba(8, 17, 31, 0.94)",
  },
  content: {
    paddingBottom: 28,
  },
  emptyState: {
    alignItems: "center",
    backgroundColor: "rgba(8, 17, 31, 0.94)",
    flex: 1,
    justifyContent: "center",
    paddingHorizontal: 28,
  },
  eyebrow: {
    color: "#8ea3b8",
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1.4,
    textTransform: "uppercase",
  },
  emptyTitle: {
    color: "#f8fafc",
    fontSize: 30,
    fontWeight: "700",
    marginTop: 12,
  },
  emptyCopy: {
    color: "#8ea3b8",
    fontSize: 14,
    lineHeight: 21,
    marginTop: 10,
    maxWidth: 420,
    textAlign: "center",
  },
  header: {
    borderBottomColor: "rgba(120, 144, 168, 0.18)",
    borderBottomWidth: 1,
    paddingHorizontal: 24,
    paddingVertical: 20,
  },
  headerText: {
    gap: 6,
  },
  title: {
    color: "#f8fafc",
    fontSize: 28,
    fontWeight: "700",
    marginTop: 6,
  },
  metaLine: {
    color: "#8ea3b8",
    fontSize: 14,
  },
  actions: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10,
    marginTop: 18,
  },
  secondaryButton: {
    borderColor: "rgba(120, 144, 168, 0.22)",
    borderRadius: 999,
    borderWidth: 1,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  secondaryButtonText: {
    color: "#c8d7e6",
    fontSize: 14,
    fontWeight: "600",
  },
  archiveButton: {
    backgroundColor: "rgba(42, 230, 184, 0.22)",
    borderRadius: 999,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  snoozeButton: {
    backgroundColor: "rgba(245, 158, 11, 0.24)",
    borderRadius: 999,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  deleteButton: {
    backgroundColor: "rgba(255, 124, 157, 0.22)",
    borderRadius: 999,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  primaryButtonText: {
    color: "#f8fafc",
    fontSize: 14,
    fontWeight: "700",
  },
  errorText: {
    color: "#fb7185",
    fontSize: 14,
    marginTop: 12,
  },
  bodyLayout: {
    gap: 18,
    paddingHorizontal: 24,
    paddingTop: 20,
  },
  bodyCard: {
    backgroundColor: "rgba(15, 23, 38, 0.92)",
    borderColor: "rgba(120, 144, 168, 0.18)",
    borderRadius: 26,
    borderWidth: 1,
    padding: 20,
  },
  bodyText: {
    color: "#dbe6f2",
    fontSize: 15,
    lineHeight: 24,
  },
  sidebar: {
    gap: 16,
  },
  sidebarCard: {
    backgroundColor: "rgba(12, 20, 34, 0.9)",
    borderColor: "rgba(120, 144, 168, 0.18)",
    borderRadius: 24,
    borderWidth: 1,
    padding: 18,
  },
  sidebarTitle: {
    color: "#c8d7e6",
    fontSize: 13,
    fontWeight: "700",
    letterSpacing: 1.1,
    marginBottom: 12,
    textTransform: "uppercase",
  },
  sidebarLabel: {
    color: "#8ea3b8",
    fontSize: 12,
    marginTop: 10,
  },
  sidebarValue: {
    color: "#f8fafc",
    fontSize: 14,
    marginTop: 3,
  },
  sidebarMuted: {
    color: "#8ea3b8",
    fontSize: 13,
  },
  attachmentCard: {
    borderColor: "rgba(120, 144, 168, 0.18)",
    borderRadius: 18,
    borderWidth: 1,
    marginTop: 10,
    padding: 14,
  },
  attachmentName: {
    color: "#f8fafc",
    fontSize: 14,
    fontWeight: "600",
    marginBottom: 4,
  },
});
