import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import type { Mailbox } from "@bastionary-mail/core";

interface FolderRailProps {
  mailboxes: Mailbox[];
  selectedMailboxId?: string | null;
  onSelect: (mailbox: Mailbox) => void;
  compact?: boolean;
}

export function FolderRail({ mailboxes, selectedMailboxId, onSelect, compact = false }: FolderRailProps) {
  if (compact) {
    return (
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.compactContent}
        style={styles.compactScroller}
      >
        {mailboxes.map((mailbox) => {
          const active = mailbox.id === selectedMailboxId;
          const unreadLabel = `Unread: ${mailbox.unreadEmails}`;
          return (
            <Pressable
              key={mailbox.id}
              accessibilityRole="button"
              accessibilityLabel={`${mailbox.name}, ${unreadLabel}`}
              accessibilityState={{ selected: active }}
              style={[styles.compactChip, active ? styles.compactChipActive : undefined]}
              onPress={() => onSelect(mailbox)}
            >
              <Text style={[styles.compactChipText, active ? styles.compactChipTextActive : undefined]}>{mailbox.name} · {unreadLabel}</Text>
            </Pressable>
          );
        })}
      </ScrollView>
    );
  }

  return (
    <View style={styles.sidebar}>
      <View style={styles.sidebarHeader}>
        <Text style={styles.sidebarEyebrow}>Folders</Text>
        <Text style={styles.sidebarTitle}>Bastionary Mail</Text>
      </View>
      <ScrollView contentContainerStyle={styles.sidebarContent}>
        {mailboxes.map((mailbox) => {
          const active = mailbox.id === selectedMailboxId;
          const unreadLabel = `Unread: ${mailbox.unreadEmails}`;
          return (
            <Pressable
              key={mailbox.id}
              accessibilityRole="button"
              accessibilityLabel={`${mailbox.name}, ${unreadLabel}`}
              accessibilityState={{ selected: active }}
              style={[styles.folderItem, active ? styles.folderItemActive : undefined]}
              onPress={() => onSelect(mailbox)}
            >
              <View>
                <Text style={[styles.folderName, active ? styles.folderNameActive : undefined]}>{mailbox.name}</Text>
                <Text style={styles.folderRole}>{mailbox.role ?? "custom"}</Text>
              </View>
              <View style={styles.countPill}>
                <Text style={styles.countText}>{unreadLabel}</Text>
              </View>
            </Pressable>
          );
        })}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  sidebar: {
    backgroundColor: "#07111f",
    borderRightColor: "rgba(120, 144, 168, 0.18)",
    borderRightWidth: 1,
    width: 272,
  },
  sidebarHeader: {
    paddingHorizontal: 20,
    paddingVertical: 20,
  },
  sidebarEyebrow: {
    color: "#8ea3b8",
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1.4,
    textTransform: "uppercase",
  },
  sidebarTitle: {
    color: "#f8fafc",
    fontSize: 24,
    fontWeight: "700",
    marginTop: 8,
  },
  sidebarContent: {
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  folderItem: {
    alignItems: "center",
    backgroundColor: "transparent",
    borderRadius: 20,
    flexDirection: "row",
    justifyContent: "space-between",
    marginBottom: 8,
    paddingHorizontal: 14,
    paddingVertical: 14,
  },
  folderItemActive: {
    backgroundColor: "rgba(91, 180, 255, 0.14)",
  },
  folderName: {
    color: "#dbe6f2",
    fontSize: 15,
    fontWeight: "600",
  },
  folderNameActive: {
    color: "#f8fafc",
  },
  folderRole: {
    color: "#8ea3b8",
    fontSize: 12,
    marginTop: 4,
    textTransform: "capitalize",
  },
  countPill: {
    backgroundColor: "rgba(120, 144, 168, 0.15)",
    borderRadius: 999,
    minWidth: 34,
    paddingHorizontal: 10,
    paddingVertical: 6,
  },
  countText: {
    color: "#f8fafc",
    fontSize: 12,
    fontWeight: "700",
    textAlign: "center",
  },
  compactScroller: {
    maxHeight: 56,
  },
  compactContent: {
    gap: 10,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  compactChip: {
    backgroundColor: "rgba(143, 210, 255, 0.08)",
    borderRadius: 999,
    paddingHorizontal: 14,
    paddingVertical: 9,
  },
  compactChipActive: {
    backgroundColor: "rgba(91, 180, 255, 0.2)",
  },
  compactChipText: {
    color: "#c8d7e6",
    fontSize: 13,
    fontWeight: "600",
  },
  compactChipTextActive: {
    color: "#f8fafc",
  },
});
