
import { View, Text, ActivityIndicator, StyleSheet } from 'react-native';

const MobileShellScreen = () => {
  return (
    <View style={styles.container}>
      <View style={styles.centeredView}>
        <Text style={styles.appName}>Bastionary Mail</Text>
        <Text style={styles.subtitle}>Loading your mail...</Text>
        <ActivityIndicator size="large" color="#38bdf8" />
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f172a',
  },
  centeredView: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  appName: {
    fontSize: 20,
    color: '#f8fafc',
  },
  subtitle: {
    fontSize: 14,
    color: '#f8fafc',
  },
});

export default MobileShellScreen;
