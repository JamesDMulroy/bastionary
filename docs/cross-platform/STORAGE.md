# Storage Options for Bastionary

## Choosing the Right Storage Solution

Bastionary allows you to choose between several storage solutions to store your data in different scenarios. The main options are:

### IndexedDB

*   **IndexedDB** is a client-side storage solution that allows for fast and efficient storage of data in a browser environment. It uses an IndexedDB object store to store data in the browser's storage area.
*   **Pros:**
    *   Fast and efficient data storage and retrieval.
    *   Supports offline data storage.
    *   Can be used for storing large amounts of data.
*   **Cons:**
    *   Limited to browser environment.
    *   Data is stored in plain text, so it's not secure.

### File System (FS)

*   **File System (FS)** storage uses the browser's file system to store data. This allows for more secure data storage as it's not stored in plain text.
*   **Pros:**
    *   More secure than IndexedDB.
    *   Can be used for storing large amounts of data.
*   **Cons:**
    *   Slower data retrieval times.
    *   Requires user interaction to access file system.

### Tauri

*   **Tauri** is a storage solution that uses a combination of IndexedDB and file system storage.
*   **Pros:**
    *   Offers both fast and secure data storage.
    *   Can be used for storing large amounts of data.
*   **Cons:**
    *   Complex setup and configuration.
    *   Requires additional setup and maintenance.

### Capacitor

*   **Capacitor** is a storage solution that uses the Capacitor framework to store data in the browser's file system.
*   **Pros:**
    *   Offers fast and secure data storage.
    *   Can be used for storing large amounts of data.
*   **Cons:**
    *   Complex setup and configuration.
    *   Requires additional setup and maintenance.

### Encryption Parity

*   All storage solutions support encryption, allowing for secure data storage.
*   **Pros:**
    *   Data is protected with encryption.
    *   Meets security requirements.
*   **Cons:**
    *   Requires additional setup and configuration.
    *   Can slow down data retrieval times.

### Quotas

*   All storage solutions have quotas for data storage.
*   **Pros:**
    *   Prevents data storage abuse.
    *   Ensures optimal storage usage.
*   **Cons:**
    *   Can be limiting for large data storage needs.
    *   Requires monitoring and management.
