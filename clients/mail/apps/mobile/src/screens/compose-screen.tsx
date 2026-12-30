import { useState } from 'react';
import { View, SafeAreaView, TextInput, Pressable, Text, KeyboardAvoidingView, Alert } from 'react-native';
import { useRouter } from 'expo-router';

const ComposeScreen = () => {
  const [to, setTo] = useState('');
  const [subject, setSubject] = useState('');
  const [body, setBody] = useState('');

  const { back } = useRouter();

  return (
    <SafeAreaView style={{ backgroundColor: '#0f172a', flex: 1, padding: 20 }}>
      <KeyboardAvoidingView behavior='height' style={{ flex: 1 }}>
          <View style={{flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16}}>
            <Pressable onPress={() => back()}>
              <Text style={{color: '#f8fafc', fontSize: 16}}>Cancel</Text>
            </Pressable>
            <Pressable onPress={() => {
              if (to.trim() && subject.trim()) {
                Alert.alert('Sent', '', [{ text: 'OK', onPress: back }]);
              } else {
                Alert.alert('Error', 'To and Subject are required', [{ text: 'OK' }]);
              }
            }}>
              <Text style={{color: '#38bdf8', fontSize: 16, fontWeight: '600'}}>Send</Text>
            </Pressable>
          </View>
          <TextInput
            placeholder="To"
            placeholderTextColor="#64748b"
            style={{height: 44, backgroundColor: '#1e293b', color: '#f8fafc', paddingHorizontal: 12, borderRadius: 8, marginBottom: 8}}
            onChangeText={setTo}
            value={to}
            autoCapitalize="none"
            keyboardType="email-address"
          />
          <TextInput
            placeholder="Subject"
            placeholderTextColor="#64748b"
            style={{height: 44, backgroundColor: '#1e293b', color: '#f8fafc', paddingHorizontal: 12, borderRadius: 8, marginBottom: 8}}
            onChangeText={setSubject}
            value={subject}
          />
          <TextInput
            placeholder="Write your message..."
            placeholderTextColor="#64748b"
            style={{flex: 1, backgroundColor: '#1e293b', color: '#f8fafc', padding: 12, borderRadius: 8, fontSize: 16, textAlignVertical: 'top'}}
            onChangeText={setBody}
            value={body}
            multiline
          />
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
};

export default ComposeScreen;
