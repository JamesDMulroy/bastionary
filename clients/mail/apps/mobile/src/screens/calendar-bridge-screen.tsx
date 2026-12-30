import { useState } from 'react';
import { View, Text, Switch, Pressable, ScrollView } from 'react-native';
import { StyleSheet } from 'react-native';

const CalendarBridgeScreen = () => {
  const [calSync, setCalSync] = useState(false);

  const styles = StyleSheet.create({
    main: {
      flex: 1,
      alignItems: 'center',
      justifyContent: 'center'
    },
    header: {
      height: 60,
      backgroundColor: '#38bdf8'
    },
    switch: {
      alignSelf: 'center'
    },
    switchText: {
      fontSize: 16,
      fontWeight: 'bold'
    },
    scrollView: {
      flex: 1,
      justifyContent: 'flex-start',
      backgroundColor: '#fff'
    },
    content: {
      padding: 16
    },
    switchLabel: {
      fontSize: 16,
      color: '#fff'
    }
  });

  return (
    <View style={styles.main}>
      <ScrollView style={styles.scrollView}>
        <View style={styles.header}>
          <Text style={styles.switchText}>Calendar Sync</Text>
          <Switch
            value={calSync}
            onValueChange={setCalSync}
            thumbColor={calSync ? '#0ea5e9' : '#64748b'}
            trackColor={{
              false: '#334155',
              true: '#0ea5e9'
            }}
            style={styles.switch}
          />
        </View>
        <View style={styles.content}>
          <Text style={styles.switchLabel}>Sync calendar events from your JMAP account</Text>
          <Text>Default Calendar</Text>
          <Text>No calendar configured</Text>
        </View>
        <Pressable style={styles.header}>
          <Text>Connect Calendar</Text>
        </Pressable>
      </ScrollView>
    </View>
  );
};

export default CalendarBridgeScreen;
