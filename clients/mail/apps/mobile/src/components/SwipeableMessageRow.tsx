import type { PropsWithChildren } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Swipeable from "react-native-gesture-handler/ReanimatedSwipeable";

// SwipeableMessageRow — mail app row gestures for the
// inbox. Pure presentational wrapper around
// `react-native-gesture-handler/ReanimatedSwipeable` (already a
// dependency in `apps/mobile/package.json`) and React Native core
// `Pressable`. No native dependency adds.
//
// Gestures (per the FEATURES `mail app row gestures` row):
//   - Left-swipe   → onArchive
//   - Right-swipe  → onDelete
//   - Long-press   → onMarkUnread
//
// "Left-swipe" follows the React Native gesture-handler convention:
// the user drags the row to the LEFT, revealing the right-side
// action panel — this is what most mail apps describe as a
// "left-swipe to archive" gesture. Mirror semantics for delete.

export interface SwipeableMessageRowProps extends PropsWithChildren {
  onArchive: () => void;
  onDelete: () => void;
  onMarkUnread: () => void;
  /** Long-press delay in ms. Defaults to 350 — matches RN's default. */
  longPressDelayMs?: number;
}

interface ActionButtonProps {
  label: string;
  backgroundColor: string;
  onPress: () => void;
  testID?: string;
}

function ActionButton({ label, backgroundColor, onPress, testID }: ActionButtonProps) {
  return (
    <Pressable
      style={[styles.actionButton, { backgroundColor }]}
      onPress={onPress}
      testID={testID}
      accessibilityRole="button"
      accessibilityLabel={label}
    >
      <Text style={styles.actionLabel}>{label}</Text>
    </Pressable>
  );
}

export function SwipeableMessageRow({
  children,
  onArchive,
  onDelete,
  onMarkUnread,
  longPressDelayMs = 350,
}: SwipeableMessageRowProps) {
  return (
    <Swipeable
      friction={1.6}
      leftThreshold={48}
      rightThreshold={48}
      overshootLeft={false}
      overshootRight={false}
      // Drag-LEFT reveals these (the row moves left, the panel sits
      // on the right). This is the "left-swipe to archive" gesture.
      renderRightActions={() => (
        <View style={styles.rightActions}>
          <ActionButton
            label="Archive"
            backgroundColor="#0f766e"
            onPress={onArchive}
            testID="swipeable-message-row-archive"
          />
        </View>
      )}
      // Drag-RIGHT reveals these (the row moves right, the panel sits
      // on the left). This is the "right-swipe to delete" gesture.
      renderLeftActions={() => (
        <View style={styles.leftActions}>
          <ActionButton
            label="Delete"
            backgroundColor="#b91c1c"
            onPress={onDelete}
            testID="swipeable-message-row-delete"
          />
        </View>
      )}
    >
      <Pressable
        onLongPress={onMarkUnread}
        delayLongPress={longPressDelayMs}
        accessibilityRole="button"
        accessibilityHint="Long press to mark as unread"
        testID="swipeable-message-row-body"
      >
        {children}
      </Pressable>
    </Swipeable>
  );
}

const styles = StyleSheet.create({
  leftActions: {
    width: 132,
    paddingLeft: 12,
    paddingRight: 10,
    paddingVertical: 6,
  },
  rightActions: {
    width: 132,
    paddingLeft: 10,
    paddingRight: 12,
    paddingVertical: 6,
  },
  actionButton: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 24,
  },
  actionLabel: {
    color: "#f8fafc",
    fontSize: 12,
    fontWeight: "700",
    letterSpacing: 0.3,
    textTransform: "uppercase",
  },
});
