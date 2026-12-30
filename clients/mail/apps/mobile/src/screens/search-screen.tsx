import { useState } from 'react';
import { View, Text, SafeAreaView, FlatList, TextInput, ActivityIndicator } from 'react-native';
import { StyleSheet } from 'react-native';
type Result = {
  id: string;
  subject: string;
  from: string;
  preview: string;
};

const SearchScreen = () => {
  const [query, setQuery] = useState('');

  const results: Result[] = [];

  const styles = StyleSheet.create({
    container: {
      // styles for the main container
    },
    input: {
      // styles for the TextInput
      fontSize: 16,
      width: 300,
      height: 40
    },
    empty: {
      // styles for the empty state
      flex: 1,
      justifyContent: 'center',
      alignItems: 'center'
    },
    subject: {
      // styles for the subject text
      color: '#000000',
      fontSize: 18
    },
    from: {
      // styles for the from text
      color: '#555555',
      fontSize: 14
    },
    preview: {
      // styles for the preview text
      color: '#666666',
      fontSize: 12
    }
  });

  return (
    <View style={styles.container}>
      <SafeAreaView style={styles.container}>
        <TextInput
          autoCapitalize="none"
          autoFocus={true}
          style={styles.input}
          value={query}
          placeholder="Search"
          onChangeText={(text) => setQuery(text)}
        />
        {query === '' ? (
          <Text style={styles.empty}>
            Tap to search...
          </Text>
        ) : (
          <View>
            <Text style={styles.empty}>
              Search results for "{query}" :
            </Text>
            <FlatList
              data={results}
              renderItem={({ item }) => (
                <View>
                  <Text style={styles.subject}>
                    {item.id}
                  </Text>
                  <Text style={styles.from}>
                    {item.from}
                  </Text>
                  <Text style={styles.preview}>
                    {item.preview}
                  </Text>
                </View>
              )}
              keyExtractor={(item) => item.id.toString()}
              ListEmptyComponent={<ActivityIndicator />}
            />
          </View>
        )}
      </SafeAreaView>
    </View>
  );
};

export default SearchScreen;
