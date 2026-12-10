**Offline-first strategy**
================

### Overview

The offline-first strategy is a development approach that focuses on building applications that can function seamlessly without an internet connection. This strategy is particularly useful for mobile apps that may experience frequent disconnections or have limited internet connectivity.

### Local-first patterns

When using the offline-first strategy, we adopt the following local-first patterns:

*   **Local data storage**: Store data locally on the user's device, rather than relying on remote servers.
*   **Client-side processing**: Perform complex computations and caching on the client-side, reducing the need for frequent network requests.
*   **Offline capabilities**: Ensure that the app can function without an internet connection.

### Queue + Replay

To handle conflicts that arise when the user reconnects, we use a queue + replay approach:

*   **Queue**: Store user actions and updates in a queue when the app is offline.
*   **Replay**: When the app reconnects, replay the queue of stored actions and updates to the server.

### Conflict UX

When conflicts arise due to concurrent updates, we provide a UX-friendly resolution:

*   **Conflict detection**: Detect conflicts using techniques such as sequence numbers or hashes.
*   **User resolution**: Prompt the user to resolve the conflict, such as by selecting the most recent or correct version of the data.

### Eventual sync

When the app reconnects, we perform an eventual sync to:

*   **Sync local data**: Synchronize local data with the server.
*   **Resolve conflicts**: Resolve any conflicts that have arisen during the offline period.
