**ADR-001: Full Directory Sync in Bastionary**
==============================

**Status: Proposed**

**Context**
-----------

Bastionary's current implementation only handles user authentication through `ldap_auth.py`, which is bind-auth-only and lacks directory sync functionality. To fully realize Bastionary's potential, we must enable directory synchronization between the user's home directory and the underlying file system. This feature will allow for seamless management of files and permissions, mirroring user actions between their local directory and the Bastionary server.

**Decision**
----------

To introduce full directory sync, we will:

*   Split the directory sync logic into a separate module (`directory_sync.py`)
*   Define a new API for file system interaction (e.g., `fs_api.py`)
*   Utilize Python's built-in `os` and `pathlib` libraries for file system interactions
*   Integrate the new module into the existing `ldap_auth.py` for bind-auth functionality
*   Develop a cron job to periodically check for changes and synchronize the directories

**Consequences**
-------------

*   Improved user experience through reduced manual file management
*   Enhanced security through real-time directory syncing
*   Simplified file organization and access control

**Alternatives**
------------

*   None identified, as the proposed solution addresses the current limitation directly
*   However, if performance becomes a concern, additional caching layers could be implemented to reduce the load on the server.
