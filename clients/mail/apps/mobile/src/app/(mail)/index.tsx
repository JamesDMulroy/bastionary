import { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text, View, useWindowDimensions } from "react-native";
import { useRouter } from "expo-router";
import type { Mailbox } from "@bastionary-mail/core";
import { FolderRail } from "@/components/FolderRail";
import { useAuth } from "@/lib/auth-context";
import { loadMailboxPageData } from "@/lib/jmap-client";

export default function MailHomeScreen() {
  const router = useRouter();
  const { signOut } = useAuth();
  const { width } = useWindowDimensions();
  const [mailboxes, setMailboxes] = useState<Mailbox[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;

    async function load() {
      try {
        setLoading(true);
        setError(null);
        const data = await loadMailboxPageData();
        if (active) {
          setMailboxes(data.mailboxes);
        }
      } catch (loadError) {
        if (active) {
          setError(loadError instanceof Error ? loadError.message : "Unable to load mailboxes.");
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
  }, []);

  const compact = width < 840;

  return (
    <View style={styles.screen}>
      {compact ? (
        <View style={styles.header}>
          <Text style={styles.eyebrow}>Mailbox</Text>
          <Text style={styles.title}>Choose a folder</Text>
          <Text style={styles.copy}>Open inbox, archive, drafts, or any custom mailbox from the native shell.</Text>
        </View>
      ) : null}
      <View style={styles.shell}>
        <FolderRail mailboxes={mailboxes} onSelect={(mailbox) => router.push(`/${mailbox.id}`)} compact={compact} />
        <View style={styles.content}>
          <View style={styles.contentHeader}>
            <View>
              <Text style={styles.eyebrow}>Bastionary Native</Text>
              <Text style={styles.title}>Private mail across iPhone and Android</Text>
            </View>
            <Pressable style={styles.signOutButton} onPress={() => void signOut()}>
              <Text style={styles.signOutText}>Sign out</Text>
            </Pressable>
          </View>
          {loading ? (
            <View style={styles.center}>
              <ActivityIndicator color="#79b9ff" size="large" />
            </View>
          ) : error ? (
            <View style={styles.card}>
              <Text style={styles.error}>{error}</Text>
            </View>
          ) : (
            <View style={styles.card}>
              <Text style={styles.cardTitle}>Folder-first navigation</Text>
              <Text style={styles.copy}>
                Beta — JMAP threading + compose + search. Mirrors the web mailbox structure, keeps auth tokens in secure storage, and uses swipe gestures for archive and delete.
              </Text>
              <View style={styles.folderGrid}>
                {mailboxes.map((mailbox) => (
                  <Pressable key={mailbox.id} style={styles.folderTile} onPress={() => router.push(`/${mailbox.id}`)}>
                    <Text style={styles.folderTileName}>{mailbox.name}</Text>
                    <Text style={styles.folderTileMeta}>
                      {mailbox.unreadEmails} unread • {mailbox.totalEmails} total
                    </Text>
                  </Pressable>
                ))}
              </View>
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
  header: {
    paddingHorizontal: 20,
    paddingTop: 18,
  },
  content: {
    flex: 1,
    padding: 20,
  },
  contentHeader: {
    alignItems: "flex-start",
    flexDirection: "row",
    justifyContent: "space-between",
    gap: 16,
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
    fontFamily: "SpaceGroteskBold",
    fontSize: 30,
    lineHeight: 34,
    marginTop: 8,
  },
  copy: {
    color: "#8ea3b8",
    fontSize: 15,
    lineHeight: 22,
    marginTop: 10,
  },
  signOutButton: {
    backgroundColor: "rgba(255,255,255,0.08)",
    borderRadius: 999,
    paddingHorizontal: 14,
    paddingVertical: 10,
  },
  signOutText: {
    color: "#f8fafc",
    fontSize: 13,
    fontWeight: "700",
  },
  center: {
    alignItems: "center",
    flex: 1,
    justifyContent: "center",
  },
  card: {
    backgroundColor: "rgba(9, 18, 31, 0.8)",
    borderColor: "rgba(120, 144, 168, 0.18)",
    borderRadius: 28,
    borderWidth: 1,
    marginTop: 20,
    padding: 22,
  },
  cardTitle: {
    color: "#f8fafc",
    fontSize: 22,
    fontWeight: "700",
  },
  folderGrid: {
    gap: 12,
    marginTop: 18,
  },
  folderTile: {
    backgroundColor: "rgba(143, 210, 255, 0.06)",
    borderRadius: 20,
    paddingHorizontal: 18,
    paddingVertical: 16,
  },
  folderTileName: {
    color: "#f8fafc",
    fontSize: 16,
    fontWeight: "700",
  },
  folderTileMeta: {
    color: "#8ea3b8",
    fontSize: 13,
    marginTop: 6,
  },
  error: {
    color: "#fb7185",
    fontSize: 14,
    lineHeight: 20,
  },
});
