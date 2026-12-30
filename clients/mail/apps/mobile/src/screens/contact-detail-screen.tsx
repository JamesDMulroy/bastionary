
import { View, Text, Pressable, StyleSheet } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { Alert } from 'react-native';

const { name = '', email = '' } = useLocalSearchParams<{ name: string, email: string }>();

const router = useRouter();

const styles = StyleSheet.create({
  container: {
    backgroundColor: '#0f172a',
    padding: 16
  },
  avatar: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: '#f8fafc'
  },
  text: {
    color: '#38bdf8',
    fontFamily: 'Arial',
    fontSize: 16,
    marginBottom: 8
  },
  textAccent: {
    color: '#fff',
    fontSize: 18
  },
  buttonsContainer: {
    flexDirection: 'row',
    marginTop: 8
  }
});

const ContactDetailScreen = () => {
  return (
    <View style={styles.container}>
      <View style={styles.avatar}>
        <View style={{ width: 48, height: 48, borderRadius: 24, backgroundColor: '#f8fafc' }}>
          <View style={{ width: 32, height: 32, borderRadius: 14, backgroundColor: '#f8fafc' }}>
            <View style={{ width: 26, height: 26, borderRadius: 14, backgroundColor: '#f8fafc' }}>
              <Text style={styles.textAccent}>{name[0]}</Text>
            </View>
            <Text style={styles.textAccent}>{name}</Text>
            <Text style={styles.text}>{email}</Text>
          </View>
          <Text style={styles.text}>{name}</Text>
          <Text style={styles.text}>{email}</Text>
        </View>
        <Text style={styles.text}>{name}</Text>
        <Text style={styles.text}>{email}</Text>
      </View>
      <View style={styles.buttonsContainer}>
        <Pressable style={styles.text} onPress={() => router.push('/compose')}>
          <Text style={styles.textAccent}>Send Email</Text>
        </Pressable>
        <Pressable style={styles.text} onPress={() => Alert.alert('Copied')}>
          <Text style={styles.textAccent}>Copy Email</Text>
        </Pressable>
      </View>
      <Text style={styles.text}>Recent Threads</Text>
      <Text style={styles.textAccent}>No recent threads</Text>
    </View>
  );
};

export default ContactDetailScreen;
