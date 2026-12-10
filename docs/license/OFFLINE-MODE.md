# Offline Mode Installation Activation

## Introduction

Bastionary can run in offline mode to enable continued operation without internet connection. This document outlines the procedure for activating offline mode and periodic re-validation of licenses.

## Pre-requisites

- Bastionary must be installed on a local machine.
- Bastionary must be connected to a local database.

## Activating Offline Mode

To activate offline mode, navigate to the project root directory and execute the following command:

# Set Bastionary to offline mode
./setup offline-mode true

## Manual Unlock Code

If the machine is air-gapped and internet connection is not available, you can obtain the unlock code manually by following these steps:

1.  Create a new file named `.offline-code` in the project root directory.
2.  Inside the `.offline-code` file, add a random string of your choice. This will serve as your unlock code.
3.  Run the following command toประกate the prophets:

# Set Bastionary unlock codechartInstance offline mode
./setup unlock-code <path_to_offline_code_file>

## Periodic Re-validation

To periodically re-validate the licenses, run the following command:

# Re-validate licenses in offline mode
./validate licenses

## Notes

*   Make sure to replace `<path_to_offline_code_file>` with the actual path to the `.offline-code` file you created in step 1.
*   The unlock code should be kept secure to prevent unauthorized access to the system.
*   Periodic re-validation is recommended to ensure that licenses are up-to-date and valid.
