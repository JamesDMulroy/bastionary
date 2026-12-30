import { useState } from 'react';
import { 
  SafeAreaView, 
  ScrollView, 
  Text, 
  View, 
  Pressable, 
  StyleSheet,
  TextInput
} from 'react-native';

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f0f0f0',
  },
  scrollContent: {
    flex: 1,
    padding: 20,
  },
  title: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#fff',
    marginBottom: 10,
  },
  fieldWrapper: {
    padding: 10,
    margin: 10,
  },
  label: {
    fontSize: 16,
    color: '#333',
  },
  input: {
    padding: 10,
    height: 40,
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 5,
  },
  btn: {
    padding: 10,
    backgroundColor: '#333',
    color: '#fff',
    borderRadius: 5,
    marginBottom: 10,
  },
  btnText: {
    fontSize: 16,
    color: '#fff',
  },
  btnDisabled: {
    backgroundColor: '#ccc',
  },
  status: {
    fontSize: 14,
    color: '#333',
  },
  statusText: {
    color: '#fff',
    marginBottom: 10,
  },
});

const MigrationScreen = () => {
  const [host, setHost] = useState('');
  const [port, setPort] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');

  const handlePress = () => {
    // TO DO: implement connection logic here
  };

  const isAllFieldsFilled = () => {
    return (
      host !== '' &&
      port !== '' &&
      username !== '' &&
      password !== ''
    );
  };

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView style={styles.scrollContent}>
        <Text style={styles.title}>Migration Screen</Text>
        <View style={styles.fieldWrapper}>
          <Text style={styles.label}>Host:</Text>
          <TextInput 
            style={styles.input} 
            onChangeText={(txt) => setHost(txt)} 
            value={host} 
          />
        </View>
        <View style={styles.fieldWrapper}>
          <Text style={styles.label}>Port:</Text>
          <TextInput 
            style={styles.input} 
            keyboardType="numeric"
            onChangeText={(txt) => setPort(txt)}
            value={port}
          />
        </View>
        <View style={styles.fieldWrapper}>
          <Text style={styles.label}>Username:</Text>
          <TextInput 
            style={styles.input} 
            onChangeText={(txt) => setUsername(txt)} 
            value={username}
          />
        </View>
        <View style={styles.fieldWrapper}>
          <Text style={styles.label}>Password:</Text>
          <TextInput 
            style={styles.input} secureTextEntry={true} 
            onChangeText={(txt) => setPassword(txt)} 
            value={password} 
          />
        </View>
        <Pressable 
          style={[styles.btn, styles.btnDisabled, {opacity: !isAllFieldsFilled() ? 0.5 : 1}]} 
          disabled={!isAllFieldsFilled()} 
          onPress={handlePress} 
        >
          <Text style={styles.btnText}>Connect</Text>
        </Pressable>
        <Text style={styles.status}>
          <Text style={styles.statusText}>
            {host} {port} {username} {password}
          </Text>
        </Text>
      </ScrollView>
    </SafeAreaView>
  );
};

export default MigrationScreen;
