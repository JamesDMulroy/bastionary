Here is the requested artifact:

# Metrics for Data Retention in Bastionary

## Overview

Bastionary's data retention policies ensure that data is stored for a specified amount of time before it is automatically removed. This section outlines the different retention bands and their corresponding storage and archival policies.

## Retention Bands

Bastionary uses the following retention bands to categorize data:

*   **Short-term**: Data stored in this band is stored for a short period of time (up to 1 month) and is subject to rollup and archival policies.
*   **Medium-term**: Data stored in this band is stored for a medium period of time (1-6 months) and is subject to archival policies.
*   **Long-term**: Data stored in this band is stored for a long period of time (6-24 months) and is subject to archival policies.
*   **Archival**: Data stored in this band is stored for an extended period of time (beyond 24 months) and is subject to specific archival policies.

## Storage Policies

*   **Rollup**: Data in the short-term retention band is stored in multiple locations to ensure high availability.
*   **Single Storage**: Data in the medium-term and long-term retention bands is stored in a single location.
*   **Archival**: Data in the archival retention band is stored in a specific archival location.

## Archival Policies

*   **Compliance**: Data in the archival retention band is stored in a format that meets regulatory requirements (e.g., GDPR, HIPAA).
*   **Data Preservation**: Data in the archival retention band is stored in a format that ensures its integrity and accessibility.
*   **Metadata**: Data in the archival retention band is accompanied by metadata that includes storage and access information.
