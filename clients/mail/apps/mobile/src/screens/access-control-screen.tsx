import { useState } from 'react';
import { View, Text, Switch, FlatList, Pressable, StyleSheet, Alert } from 'react-native';

const AccessControlScreen = () => {
  const [isOwner, setIsOwner] = useState(true);
  const [canSendEmail, setCanSendEmail] = useState(true);
  const [canManageLabels, setCanManageLabels] = useState(true);
  const [canDeleteMessages, setCanDeleteMessages] = useState(true);
  const [canManageFilters, setCanManageFilters] = useState(true);

  const styles = StyleSheet.create({
    container: {
      backgroundColor: '#fff',
      padding: 10,
    },
    card: {
      backgroundColor: '#f0f0f0',
      padding: 10,
    },
    row: {
      flexDirection: 'row',
      alignItems: 'center',
      justifyContent: 'space-between',
      padding: 10,
    },
    label: {
      flex: 1,
    },
    button: {
      width: 100,
    },
    buttonText: {
      fontSize: 14,
    },
  });

  const trackColor = {
    false: '#334155',
    true: '#0ea5e9',
  };

  return (
    <View style={styles.container}>
      <View style={styles.card}>
        <View style={styles.row}>
          <Text style={styles.label}>Is Owner:</Text>
          <Switch
            thumbColor={isOwner ? trackColor.true : trackColor.false}
            trackColor={{ false: '#334155', true: '#0ea5e9' }}
            value={isOwner}
            onValueChange={(value) => setIsOwner(value)}
          />
        </View>
        <FlatList
          data={['Send Email', 'Manage Labels', 'Delete Messages', 'Manage Filters']}
          renderItem={({ item }) => (
            <View style={styles.row}>
              <Text style={styles.label}>{item}</Text>
              <Switch
                thumbColor={canSendEmail ? trackColor.true : trackColor.false}
                trackColor={{ false: '#334155', true: '#0ea5e9' }}
                value={canSendEmail}
                onValueChange={(value) => setCanSendEmail(value)}
              />
            </View>
          )}
          keyExtractor={(item) => item}
        />
        <FlatList
          data={['Delete Messages', 'Manage Filters']}
          renderItem={({ item }) => (
            <View style={styles.row}>
              <Text style={styles.label}>{item}</Text>
              <Switch
                thumbColor={canDeleteMessages ? trackColor.true : trackColor.false}
                trackColor={{ false: '#334155', true: '#0ea5e9' }}
                value={canDeleteMessages}
                onValueChange={(value) => setCanDeleteMessages(value)}
              />
            </View>
          )}
          keyExtractor={(item) => item}
        />
        <FlatList
          data={['Manage Filters']}
          renderItem={({ item }) => (
            <View style={styles.row}>
              <Text style={styles.label}>{item}</Text>
              <Switch
                thumbColor={canManageFilters ? trackColor.true : trackColor.false}
                trackColor={{ false: '#334155', true: '#0ea5e9' }}
                value={canManageFilters}
                onValueChange={(value) => setCanManageFilters(value)}
              />
            </View>
          )}
          keyExtractor={(item) => item}
        />
        <Pressable style={styles.button} onPress={() => Alert.alert('Changes Saved!')}>
          <Text style={styles.buttonText}>Save Changes</Text>
        </Pressable>
      </View>
    </View>
  );
};

export default AccessControlScreen;
