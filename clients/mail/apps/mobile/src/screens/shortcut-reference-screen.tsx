import React from 'react';
import { 
  View, 
  Text, 
  FlatList, 
  StyleSheet, 
} from 'react-native';

// Removed Colors from here as it's not a valid module

const theme = {
  mainText: '#000000',
  // Add other color constants here
};

const ShortcutReferenceScreen: React.FC = () => {
  const shortcuts = [
    {
      label: 'J/K',
      title: 'Go to next/previous message'
    },
    {
      label: 'G+',
      title: 'Go to inbox'
    },
    {
      label: 'G+S',
      title: 'Go to starred'
    },
    {
      label: 'C',
      title: 'Compose'
    },
    {
      label: 'R',
      title: 'Reply'
    },
    {
      label: 'F',
      title: 'Forward'
    },
    {
      label: 'E',
      title: 'Archive'
    },
    {
      label: '#',
      title: 'Delete'
    },
    {
      label: '*+A',
      title: 'Select all'
    }
  ];

  const [isDarkTheme, setIsDarkTheme] = React.useState(false); // Changed to false by default

  const styles = StyleSheet.create({
    screen: {
      backgroundColor: isDarkTheme ? '#0f172a' : '#f5f5f5'
    },
    row: {
      height: 60,
      padding: 10,
      flexDirection: 'row',
      alignItems: 'center'
    },
    shortcut: {
      backgroundColor: '#1e293b',
      width: 40,
      height: 40,
      borderRadius: 5,
      justifyContent: 'center',
      alignItems: 'center'
    },
    keyText: {
      fontSize: 16,
      color: theme.mainText, // Changed to theme.mainText
      textAlign: 'center'
    },
    title: {
      fontSize: 16,
      color: theme.mainText, // Changed to theme.mainText
      flex: 1
    }
  });

  return (
    <View style={styles.screen}>
      <FlatList
        data={shortcuts}
        keyExtractor={(item) => item.label}
        renderItem={({ item }) => (
          <View style={styles.row}>
            <View style={styles.shortcut}>
              <Text style={styles.keyText}>
                {item.label}
              </Text>
            </View>
            <Text style={styles.title}>
              {item.title}
            </Text>
          </View>
        )}
      />
    </View>
  );
};

export default ShortcutReferenceScreen;
