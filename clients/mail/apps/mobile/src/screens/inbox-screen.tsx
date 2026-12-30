
import { View, Text, Pressable, StyleSheet } from 'react-native';

const InboxScreen = () => {
  return (
    <View style={styles.container}>
      <View style={styles.centered}>
        <Text style={styles.title}>'✉'</Text>
        <Text style={styles.text}>Your inbox is empty</Text>
        <Text style={styles.text}>Messages will appear here</Text>
        <Pressable style={styles.refresh}>
          <Text>Refresh</Text>
        </Pressable>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  centered: {
    flex: 1,
  },
  title: {
    fontSize: 64,
  },
  text: {
    fontSize: 18,
    color: '#94a3b8',
  },
  refresh: {
    padding: 10,
  },
});

export default InboxScreen;
