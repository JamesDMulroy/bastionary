import * as React from 'react';
import { View, Switch, Text, ScrollView, StyleSheet } from 'react-native';

const AISettingsScreen = () => {
  const [smartComposeEnabled, setSmartComposeEnabled] = React.useState(false);
  const [priorityInboxEnabled, setPriorityInboxEnabled] = React.useState(false);
  const [autoSummaryEnabled, setAutoSummaryEnabled] = React.useState(false);
  const [spamDetectionEnabled, setSpamDetectionEnabled] = React.useState(false);

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.scrollViewContent}>
        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>AI Features</Text>
        </View>
        <View style={styles.featureRow}>
          <Switch
            style={styles.featureToggle}
            value={smartComposeEnabled}
            onValueChange={(value) => setSmartComposeEnabled(value)}
          />
          <Text style={styles.featureLabel}>Smart Compose</Text>
        </View>
        <View style={styles.featureRow}>
          <Switch
            style={styles.featureToggle}
            value={priorityInboxEnabled}
            onValueChange={(value) => setPriorityInboxEnabled(value)}
          />
          <Text style={styles.featureLabel}>Priority Inbox</Text>
        </View>
        <View style={styles.featureRow}>
          <Switch
            style={styles.featureToggle}
            value={autoSummaryEnabled}
            onValueChange={(value) => setAutoSummaryEnabled(value)}
          />
          <Text style={styles.featureLabel}>Auto-Summary</Text>
        </View>
        <View style={styles.featureRow}>
          <Switch
            style={styles.featureToggle}
            value={spamDetectionEnabled}
            onValueChange={(value) => setSpamDetectionEnabled(value)}
          />
          <Text style={styles.featureLabel}>Spam Detection</Text>
        </View>
        <Text style={styles.modelText}>Bastionary AI (cloud)</Text>
        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>Privacy</Text>
        </View>
        <Text style={styles.privacyNote}>
          Email content is processed server-side to generate suggestions.
        </Text>
      </ScrollView>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f172a',
    padding: 10,
  },
  scrollViewContent: {
    padding: 10,
  },
  sectionHeader: {
    marginBottom: 10,
    padding: 5,
  },
  sectionTitle: {
    fontSize: 16,
    color: '#1e293b',
  },
  featureRow: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 10,
  },
  featureToggle: {
    marginRight: 10,
  },
  featureLabel: {
    fontSize: 14,
  },
  modelText: {
    fontSize: 14,
    color: '#38bdf8',
  },
  privacyNote: {
    fontSize: 12,
    color: '#38bdf8',
  },
});
