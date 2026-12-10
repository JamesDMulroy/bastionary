# Deletion Flow
### Overview

This document outlines the process and considerations for deleting an entity across multiple systems.

### Deletion Across Systems

*   **Pre-requisites:**
    *   The entity to be deleted has been flagged for deletion in the Bastionary dashboard.
    *   The deletion process has been initiated by authorized personnel.
*   **Deletion Process:**
    *   The deletion process will be performed in the following order:
        1.  **DSAR**: The deletion will be executed on the DSAR database.
        2.  **Propagation**: The deletion will be propagated to other systems that reference the deleted entity.
        3.  **Audit Trail**: An entry will be recorded in the audit trail to reflect the deletion.
*   **Considerations:**
    *   The deletion process will be performed in a way that minimizes data loss and ensures data consistency across systems.
    *   The deletion process may be cascaded to other systems if necessary, with careful consideration given to potential dependencies and cascading effects.
*   **Vendor Cascading:**
    *   If a vendor has been identified as having a dependency on the deleted entity, the deletion process will be cascaded to the vendor system.
    *   The vendor will be notified and informed of the deletion, and their system will be updated accordingly.
*   **Post-Deletion Checks:**
    *   After the deletion process has been completed, the system will be checked to ensure that all dependencies have been updated correctly.
    *   Any errors or inconsistencies will be identified and addressed.
### Artifact Versioning

*   **Artifact Versioning:** In the event that the deletion process results in a conflict, artifact versioning will be employed to resolve the issue.
*   **Versioning Scheme:**
    *   The versioning scheme will be based on a combination of date and time.
    *   Each version will be uniquely identified and tracked.
*   **Conflict Resolution:**
    *   In the event of a conflict, the version with the higher version number will be considered the authoritative version.
