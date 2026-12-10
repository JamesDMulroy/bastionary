# SESSION-RESUME

## Overview

Bastionary Session Resume is a component that handles session recovery and management.

### Features

*   **Token Refresh**: Refresh session tokens periodically to maintain session state.
*   **Idle Reconnect**: Reconnect the session when the app goes out of focus or is idle.
*   **Last-Known-Good State Restore**: Restore the session state from the last known good state when the app is restarted.

### How it works

*   The session resume component uses a local storage to store the session state.
*   The `token_refresh` function refreshes the session token and updates the local storage with the new token.
*   The `idle_reconnect` function checks for idleness and reconnects the session when necessary.
*   The `last_known_good_state_restore` function restores the session state from the last known good state.

### Example Use Cases

*   **Token Refresh**: When a user is logged in and is idle for an extended period of time, the token refresh will refresh the session token and maintain the user's login state.
*   **Idle Reconnect**: When the user returns to the app after being idle for an extended period of time, the `idle_reconnect` function will reconnect the session and restore the user's login state.
*   **Last-Known-Good State Restore**: When the app is restarted or the user clears the app's data, the `last_known_good_state_restore` function will restore the session state from the last known good state.

### API

*   **token_refresh**: Refreshes the session token and updates the local storage with the new token.
*   **idle_reconnect**: Checks for idleness and reconnects the session when necessary.
*   **last_known_good_state_restore**: Restores the session state from the last known good state.

### Configuration

*   The component can be configured with the following options:
    *   `token_refresh_interval`: The interval at which to refresh the session token.
    *   `idle_timeout`: The timeout in seconds before idling the session.
    *   `last_known_good_state_duration`: The duration to store the session state.
