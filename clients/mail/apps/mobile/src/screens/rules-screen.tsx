import React from 'react';
import { View, FlatList, Pressable, Switch, Text } from 'react-native';
import { StyleSheet } from 'react-native';

interface Rule {
  id: string;
  condition: string;
  action: string;
  enabled: boolean;
}


const RulesScreen = () => {
  const [rules, setRules] = React.useState<Rule[]>([
    { id: 'rule1', condition: 'Email from John', action: 'Move to inbox', enabled: true },
    { id: 'rule2', condition: 'Email from Jane', action: 'Delete', enabled: true },
  ]);

  const handleDeleteRule = (rule: Rule) => {
    const newRules = rules.filter((r: Rule) => r.id !== rule.id);
    setRules(newRules);
  };

  const handleToggleRule = (rule: Rule) => {
    const newRules = rules.map((r: Rule) => r.id === rule.id ? { ...rule, enabled: !rule.enabled } : r);
    setRules(newRules);
  };

  return (
    <View style={styles.container}>
      <FlatList
        data={rules}
        keyExtractor={(item: Rule) => item.id}
        renderItem={({ item }) => (
          <View style={styles.ruleCard}>
            <Text style={styles.conditionText}>{item.condition}</Text>
            <Text style={styles.actionText}>{item.action}</Text>
            <Switch
              value={item.enabled}
              onValueChange={() => handleToggleRule(item)}
            />
            <Pressable style={styles.deleteButton} onPress={() => handleDeleteRule(item)}>
              <Text style={styles.deleteText}>Delete</Text>
            </Pressable>
          </View>
        )}
      />
      <View style={styles.bottomContainer}>
        <Pressable style={styles.createButton} onPress={() => console.log('Create Rule')}>
          <Text style={styles.createText}>Create Rule</Text>
        </Pressable>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#333',
  },
  ruleCard: {
    padding: 16,
    backgroundColor: '#444',
    marginBottom: 8,
  },
  conditionText: {
    color: '#fff',
  },
  actionText: {
    color: '#fff',
  },
  deleteButton: {
    padding: 8,
    backgroundColor: '#555',
  },
  deleteText: {
    color: '#fff',
  },
  bottomContainer: {
    padding: 16,
  },
  createButton: {
    padding: 8,
    backgroundColor: '#555',
  },
  createText: {
    color: '#fff',
  },
});

export default RulesScreen;
