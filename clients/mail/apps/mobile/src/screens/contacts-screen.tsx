import React from 'react';
import { View, Text, StyleSheet, TextInput, FlatList } from 'react-native';

const ContactsScreen = () => {
  const [searchQuery, setSearchQuery] = React.useState('');

  const searchContacts = (searchQuery: string) => {
    if (searchQuery) {
      return contacts.filter((contact: { id: string, name: string, email: string }) =>
        contact.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        contact.email.toLowerCase().includes(searchQuery.toLowerCase())
      );
    }
      return contacts;
  };

  const handleSearch = (searchQuery: string) => {
    setSearchQuery(searchQuery);
  };

  const contacts = [
    {
      id: '1',
      name: 'John Doe',
      email: 'john.doe@example.com',
    },
    {
      id: '2',
      name: 'Jane Doe',
      email: 'jane.doe@example.com',
    },
    {
      id: '3',
      name: 'Jane Smith',
      email: 'jane.smith@example.com',
    },
  ];

  return (
    <View style={styles.container}>
      <View style={styles.searchInputContainer}>
        <TextInput
          style={styles.searchInput}
          placeholder="Search by name or email"
          value={searchQuery}
          onChangeText={(searchQuery: string) => handleSearch(searchQuery)}
        />
      </View>
      <FlatList
        data={searchContacts(searchQuery)}
        keyExtractor={(item) => item.id}
        renderItem={({ item: contact }) => (
          <View style={styles.surface}>
            <View style={styles.contactRow}>
              <View style={styles.contactAvatar}>
                <Text style={styles.contactInitial}>{contact.name[0]}</Text>
              </View>
              <Text style={styles.contactName}>{contact.name}</Text>
              <Text style={styles.contactEmail}>{contact.email}</Text>
            </View>
          </View>
        )}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  searchInputContainer: {
    padding: 10,
  },
  searchInput: {
    padding: 10,
    fontSize: 16,
  },
  surface: {
    padding: 10,
    borderRadius: 10,
    elevation: 5,
  },
  contactRow: {
    flexDirection: 'row',
    padding: 10,
  },
  contactAvatar: {
    width: 40,
    height: 40,
    borderWidth: 1,
  },
  contactInitial: {
    fontSize: 16,
  },
  contactName: {
    fontSize: 16,
    fontWeight: 'bold',
  },
  contactEmail: {
    color: '#333',
  },
});

export default ContactsScreen;
