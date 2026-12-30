import { useState } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, } from 'react-native';

interface ThreadMessage {
  id: string;
  from: string;
  date: string;
  body: string;
  expanded: boolean;
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#333',
  },
  message: {
    padding: 10,
    borderBottomWidth: 1,
    borderColor: '#ddd',
    backgroundColor: '#f5f5f5',
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  from: {
    fontWeight: 'bold',
    color: '#333',
  },
  body: {
    color: '#333',
  },
  preview: {
    color: '#999',
  },
  date: {
    color: '#555',
  },
  replyButton: {
    backgroundColor: '#ccc',
  },
  reply: {
    color: '#777',
  },
});

const ThreadScreen = () => {
  const [messages, setMessages] = useState([
    { id: '1', from: 'sender@example.com', date: '11 May 2026 09:00', body: 'Hello, this is the first message.', expanded: false },
    { id: '2', from: 'recipient@example.com', date: '11 May 2026 10:30', body: 'Thanks for reaching out. I will get back to you shortly.', expanded: true },
  ]);

  const [expanded, setExpanded] = useState('2');
  const [isExpanded, setIsExpanded] = useState(true);

  const handleMessageTap = (id: string) => {
    if (id === expanded) {
      setExpanded(id);
      setIsExpanded(!isExpanded);
    }
  };

  const handleReplyTap = (id: string) => {
    console.log('Reply tapped on message:', id);
  };

  return (
    <View style={styles.container}>
      <FlatList
        data={messages}
        keyExtractor={(item: ThreadMessage) => item.id}
        renderItem={({ item }) => (
          <TouchableOpacity
            style={styles.message}
            onPress={() => handleMessageTap(item.id)}
          >
            <View style={styles.row}>
              <Text style={styles.from}>{item.from}</Text>
              {isExpanded && (
                <Text style={styles.body}>{item.body}</Text>
              )}
              {!isExpanded && (
                <Text style={styles.preview}>{item.body.substring(0, 50)}...</Text>
              )}
              <Text style={styles.date}>{item.date}</Text>
            </View>
          </TouchableOpacity>
        )}
      />
      <TouchableOpacity style={styles.replyButton} onPress={() => handleReplyTap(expanded)}>
        <Text style={styles.reply}>Reply</Text>
      </TouchableOpacity>
    </View>
  );
};

export default ThreadScreen;
