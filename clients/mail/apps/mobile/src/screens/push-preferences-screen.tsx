import { useState } from 'react';
import { View, Text, ScrollView, Switch, StyleSheet } from 'react-native';

const PushPreferencesScreen = () => {
  const [newMsg, setNewMsg] = useState(false);
  const [replies, setReplies] = useState(false);
  const [mentions, setMentions] = useState(false);
  const [newsletter, setNewsletter] = useState(false);
  const [quietHours, setQuietHours] = useState(false);

  const styles = StyleSheet.create({
    container: {
      flex: 1
    },
    sectionTitle: {
      fontSize: 16,
      fontWeight: 'bold',
      marginBottom: 10
    },
    row: {
      flexDirection: 'row'
    },
    rowLabel: {
      flex: 1
    }
  });

  return (
    <ScrollView>
      <View style={styles.container}>
        <Text style={styles.sectionTitle}>Notifications</Text>
        <View style={styles.row}>
          <Text style={styles.rowLabel}>New Messages</Text>
          <Switch
            value={newMsg}
            onValueChange={(value) => setNewMsg(value)}
            thumbColor="#007aff"
            trackColor={{ false: '#ccc', true: '#000' }}
          />
        </View>
        <View style={styles.row}>
          <Text style={styles.rowLabel}>Replies</Text>
          <Switch
            value={replies}
            onValueChange={(value) => setReplies(value)}
            thumbColor="#007aff"
            trackColor={{ false: '#ccc', true: '#000' }}
          />
        </View>
        <View style={styles.row}>
          <Text style={styles.rowLabel}>Mentions</Text>
          <Switch
            value={mentions}
            onValueChange={(value) => setMentions(value)}
            thumbColor="#007aff"
            trackColor={{ false: '#ccc', true: '#000' }}
          />
        </View>
        <View style={styles.row}>
          <Text style={styles.rowLabel}>Newsletter</Text>
          <Switch
            value={newsletter}
            onValueChange={(value) => setNewsletter(value)}
            thumbColor="#007aff"
            trackColor={{ false: '#ccc', true: '#000' }}
          />
        </View>
        <View style={styles.sectionTitle}>Quiet Hours</View>
        <View style={styles.row}>
          <Text style={styles.rowLabel}>Quiet Hours</Text>
          <Switch
            value={quietHours}
            onValueChange={(value) => setQuietHours(value)}
            thumbColor="#007aff"
            trackColor={{ false: '#ccc', true: '#000' }}
          />
          {quietHours && (
            <>
              <View style={styles.row}>
                <Text style={styles.rowLabel}>Start Time</Text>
                <Text style={styles.rowLabel}>08:00</Text>
              </View>
              <View style={styles.row}>
                <Text style={styles.rowLabel}>End Time</Text>
                <Text style={styles.rowLabel}>09:00</Text>
              </View>
            </>
          )}
        </View>
      </View>
    </ScrollView>
  );
};

export default PushPreferencesScreen;
