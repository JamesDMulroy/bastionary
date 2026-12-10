# NOTIFICATIONS

## Overview

This document outlines the notification system used in the Bastionary app.

## APNs (Apple Push Notification Service) Integration

*   **APNs Setup**

    *   **Server-Side Integration**

        *   The server-side integration will need to be configured to handle APNs requests.
        *   Set up a APNs certificate and key pair on your server.
        *   Create a new APNs certificate on your server using the [Apple Developer Certificate](https://developer.apple.com/certificates)
    *   **Client-Side Integration**

        *   In the client-side integration, the app will use the APNs certificate to authenticate and send notifications.
        *   The `Bastionary` SDK will handle the APNs requests and responses.
        *   The app will need to store the APNs token on the server-side for future reference.

## FCM (Firebase Cloud Messaging) Integration

*   **FCM Setup**

    *   Create a new FCM project in the Firebase console.
    *   Set up a Firebase API key on the server-side.
    *   Install the Firebase SDK on your app.
*   **Client-Side Integration**

    *   In the client-side integration, the app will use FCM to send and receive notifications.
    *   The `Bastionary` SDK will handle the FCM requests and responses.

## Web-Push Integration

*   **Web-Push Setup**

    *   Create a new Web-Push project on your server.
    *   Set up a Web-Push API key on your server.
    *   Install the Web-Push SDK on your app.
*   **Client-Side Integration**

    *   In the client-side integration, the app will use Web-Push to send and receive notifications.
    *   The `Bastionary` SDK will handle the Web-Push requests and responses.

## Opt-in Flow

*   The user will need to opt-in to notifications on the app.
*   The `Bastionary` SDK will handle the opt-in flow and request the necessary permissions.
*   The user will be able to opt-out of notifications at any time.

## Severity Classes

*   **Notification Severity Classes**

    *   The `Bastionary` SDK will use severity classes to categorize and handle notifications.
    *   The severity classes will be used to determine the notification behavior.
*   **Default Severity Class**

    *   The default severity class will be set to `INFO`.
    *   The app will be able to override this class on the client-side.

**Severity Classes Options**

*   **INFO**
*   **ERROR**
*   **WARNING**
*   **CRITICAL**

**Example**

```java
import bastionary.notifications.NotificationSeverity;

public class MyApplication {
    // Set the default severity class
    public static void setDefaultSeverityClass(NotificationSeverity severityClass) {
        // Set the default severity class to INFO
        NotificationSeverity.INFO;
    }
}

This is a markdown file that documents the notification system used in the Bastionary app. It covers APNs, FCM, Web-Push, opt-in flow, and severity classes.
