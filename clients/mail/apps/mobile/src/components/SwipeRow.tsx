import type { PropsWithChildren } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Swipeable from "react-native-gesture-handler/ReanimatedSwipeable";

interface SwipeRowProps extends PropsWithChildren {
  onArchive: () => void;
  onSnooze: () => void;
  onDelete: () => void;
}

function ActionButton({
  label,
  backgroundColor,
  onPress,
}: {
  label: string;
  backgroundColor: string;
  onPress: () => void;
}) {
  return (
    <Pressable style={[styles.actionButton, { backgroundColor }]} onPress={onPress}>
      <Text style={styles.actionLabel}>{label}</Text>
    </Pressable>
  );
}

export function SwipeRow({ children, onArchive, onSnooze, onDelete }: SwipeRowProps) {
  return (
    <Swipeable
      friction={1.6}
      leftThreshold={48}
      rightThreshold={48}
      overshootLeft={false}
      overshootRight={false}
      renderLeftActions={() => (
        <View style={styles.leftActions}>
          <ActionButton label="Archive" backgroundColor="#0f766e" onPress={onArchive} />
          <ActionButton label="Snooze" backgroundColor="#b45309" onPress={onSnooze} />
        </View>
      )}
      renderRightActions={() => (
        <View style={styles.rightActions}>
          <ActionButton label="Delete" backgroundColor="#b91c1c" onPress={onDelete} />
        </View>
      )}
    >
      {children}
    </Swipeable>
  );
}

const styles = StyleSheet.create({
  leftActions: {
    flex: 1,
    flexDirection: "row",
    gap: 10,
    paddingHorizontal: 12,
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
