import React from 'react';
import { View, FlatList, Pressable, Alert, StyleSheet, Text } from 'react-native';

type Label = {
  id: string,
  name: string,
  color: string
};

const LabelSettingsScreen: React.FC = () => {
  const [labels, setLabels] = React.useState<Label[]>([]);

  return (
    <FlatList
      data={labels}
      keyExtractor={(item) => item.id}
      renderItem={({ item }) => (
        <View>
          <View style={styles.container}>
            <View style={styles.dot} />
            <Text style={styles.name}>{item.name}</Text>
          </View>
          <Pressable style={styles.deleteBtn} onPress={() => {
            Alert.alert('Delete Label', '', [
              {
                text: 'Delete',
                onPress: () => {
                  setLabels(labels.filter((label) => label.id !== item.id));
                },
              },
            ], { cancelable: true });
          }}>
            <Text style={styles.deleteText}>Delete</Text>
          </Pressable>
        </View>
      )}
    />
  );
};

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    padding: 16,
  },
  row: {
    padding: 16,
  },
  dot: {
    width: 10,
    height: 10,
    borderRadius: 10,
    backgroundColor: 'red',
  },
  name: {
    fontSize: 16,
  },
  deleteBtn: {
    padding: 8,
  },
  deleteText: {
    fontSize: 14,
  },
  addBtn: {
    padding: 8,
  },
  addBtnText: {
    fontSize: 14,
  },
});

export default LabelSettingsScreen;
