
import { View, Text, TouchableOpacity, ScrollView, StyleSheet } from 'react-native';

const ReaderScreen = () => {
  const styles = StyleSheet.create({
    container: {
      width: '100%',
      height: '100%',
      padding: 16,
      backgroundColor: '#f0f0f0',
    },
    card: {
      backgroundColor: '#fff',
      padding: 16,
      borderRadius: 8,
      elevation: 1,
    },
    fromText: {
      color: '#333',
      fontSize: 14,
      fontWeight: 'bold',
    },
    subject: {
      color: '#333',
      fontSize: 16,
      marginBottom: 8,
    },
    dateText: {
      color: '#999',
      fontSize: 12,
    },
    divider: {
      height: 1,
      backgroundColor: '#ddd',
      width: '100%',
    },
    body: {
      padding: 16,
    },
    buttonRow: {
      flexDirection: 'row',
      justifyContent: 'space-between',
      alignItems: 'center',
      padding: 16,
      backgroundColor: '#ddd',
      elevation: 2,
    },
    button: {
      padding: 8,
      borderRadius: 4,
      elevation: 1,
    },
    buttonText: {
      color: '#333',
      fontSize: 14,
      fontWeight: 'bold',
      padding: 4,
    },
  });

  return (
    <View style={styles.container}>
      <ScrollView>
        <View style={styles.card}>
          <Text style={styles.fromText}>John Doe</Text>
          <Text style={styles.subject}>Subject: Hello world!</Text>
          <Text style={styles.dateText}>2022-01-01 12:00</Text>
          <View style={styles.divider} />
          <Text style={styles.body}>
            This is a sample body text.
          </Text>
          <View style={styles.buttonRow}>
            <TouchableOpacity style={[styles.button, styles.buttonRow]}>
              <Text style={styles.buttonText}>Reply</Text>
            </TouchableOpacity>
            <TouchableOpacity style={[styles.button, styles.buttonRow]}>
              <Text style={styles.buttonText}>Forward</Text>
            </TouchableOpacity>
            <TouchableOpacity style={[styles.button, styles.buttonRow]}>
              <Text style={styles.buttonText}>Delete</Text>
            </TouchableOpacity>
          </View>
        </View>
      </ScrollView>
    </View>
  );
};

export default ReaderScreen;
