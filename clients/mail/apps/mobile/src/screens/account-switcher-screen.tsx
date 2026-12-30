import { useState } from 'react';
import { View, Text, Pressable, FlatList, StyleSheet } from 'react-native';

type Account = {
  id: string;
  email: string;
  name: string;
};

const ACCOUNTS: Account[] = [
  { id: '1', email: 'user@example.com', name: 'User' },
  { id: '2', email: 'admin@example.com', name: 'Admin' },
];

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f172a',
  },
  card: {
    backgroundColor: '#1e293b',
    margin: 8,
    padding: 16,
    borderRadius: 8,
  },
  avatar: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: '#38bdf8',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  initial: {
    color: '#0f172a',
    fontSize: 18,
    fontWeight: 'bold',
  },
  email: {
    color: '#f8fafc',
    fontSize: 14,
  },
  check: {
    color: '#38bdf8',
    fontSize: 18,
  },
  addBtn: {
    margin: 16,
    padding: 14,
    backgroundColor: '#1e293b',
    borderRadius: 8,
    alignItems: 'center',
  },
  addText: {
    color: '#38bdf8',
    fontSize: 16,
  },
});

export default function AccountSwitcherScreen() {
  const [activeId, setActiveId] = useState('1');
  return (
    <View style={styles.container}>
      <FlatList
        data={ACCOUNTS}
        keyExtractor={(a: Account) => a.id}
        renderItem={({ item }: { item: Account }) => (
          <Pressable
            style={styles.card}
            onPress={() => setActiveId(item.id)}
          >
            <View style={{ flexDirection: 'row' as const, alignItems: 'center' as const }}>
              <View style={styles.avatar}>
                <Text style={styles.initial}>{item.name[0]}</Text>
              </View>
              <Text style={styles.email}>{item.email}</Text>
              {item.id === activeId && (
                <Text style={styles.check}>✓</Text>
              )}
            </View>
          </Pressable>
        )}
      />
      <Pressable style={styles.addBtn}>
        <Text style={styles.addText}>+ Add Account</Text>
      </Pressable>
    </View>
  );
}
