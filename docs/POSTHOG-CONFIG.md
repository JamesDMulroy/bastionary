**POSTHOG-CONFIG.md**
================

## Overview

The following is a markdown document outlining the settings and configurations for the app Bastionary.

### Event Taxonomy

*   **Event categories**: Users can be grouped into different event categories. The default categories are:
    *   User
    *   Action
    *   Error
*   **Custom categories**: Users can create their own custom categories for events.

### Opt-in Flow

1.  **User selection**: Users can select which events they want to opt-in or opt-out from.
2.  **Default setting**: Events are set to opt-in by default.
3.  **User consent**: Users must consent to sending data for each event they have opted-in to.

### EU vs US Instance

*   **EU instance**: The EU instance of the app is configured for GDPR compliance. This includes features such as:
    *   **Data storage**: Data is stored in the EU region.
    *   **Data retention**: Data is retained for a shorter period in the EU instance.
*   **US instance**: The US instance of the app is not GDPR compliant and has different features such as:
    *   **Data storage**: Data is stored in the US region.
    *   **Data retention**: Data is retained for a longer period in the US instance.

### Session Recording Controls

*   **Session recording**: Sessions can be recorded for user interactions with the app.
*   **Session recording settings**: Users can opt-in or opt-out of session recording.

### Feature Flag Bridge

*   **Feature flag**: Users can enable or disable features of the app through the feature flag.
*   **Feature flag settings**: Users can customize feature flag settings to their liking.
*   **Feature flag bridge**: The feature flag bridge connects the feature flag settings to the app.
