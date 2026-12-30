import { useState } from 'react';
import { View, Text, Switch, ScrollView, Pressable, Alert, StyleSheet } from 'react-native';

const CryptoSettingsScreen = () => {
  const [e2e, setE2e] = useState(false);

  const styles = StyleSheet.create({
    sectionTitle: {
      // add your styles here
    },
    row: {
      // add your styles here
    },
    warning: {
      // add your styles here
    },
    button: {
      // add your styles here
    },
  });

  return (
    <ScrollView>
      <Text style={styles.sectionTitle}>E2E Settings</Text>
      <View style={styles.row}>
        <Text>Your Public Key</Text>
        <Switch
          value={e2e}
          onValueChange={setE2e}
          thumbColor={e2e ? '#0ea5e9' : '#64748b'}
          trackColor={{ false: '#334155', true: '#0ea5e9' }}
        />
      </View>
      <Text style={styles.warning}>{e2e ? 'No key configured' : ''}</Text>
      <View style={styles.row}>
        <Pressable onPress={() => {
          Alert.alert(
            'Public Key',
            'Do you want to configure public key?',
            [
              { text: 'OK', style: 'cancel' }
            ],
            { cancelable: true }
          )
        }}>
          <Text style={styles.button}>Configure Public Key</Text>
        </Pressable>
        <Pressable onPress={() => {
          Alert.alert(
            'Delete Public Key',
            'Are you sure you want to delete public key?',
            [
              { text: 'Delete', style: 'destructive' },
              { text: 'Cancel', style: 'cancel' }
            ],
            { cancelable: true }
          )
        }}>
          <Text style={styles.button}>Delete Public Key</Text>
        </Pressable>
      </View>
    </ScrollView>
  );
};

export default CryptoSettingsScreen;
