# Bulk Actions
### Table of Contents
1. [Confirmation Rituals](#confirmation-rituals)
2. [Dry-Run](#dry-run)
3. [Rollback Path](#rollback-path)
4. [Throttling](#throttling)

### Confirmation Rituals

When executing a bulk action, it's essential to have a well-defined confirmation process to prevent accidental data modification. Here are some possible confirmation rituals:

* **Double-click confirmation**: When a user clicks the "Execute" button, a confirmation dialog is displayed asking if they are sure they want to execute the action. The dialog should include details about the action and any irreversible changes that will occur.
* **Confirmation dialog box**: A separate dialog box appears with a "Confirm" and "Cancel" button. The user must click "Confirm" to proceed with the action.
* **Warning message**: A warning message is displayed on the screen before executing the action, alerting the user to the consequences of their actions.

### Dry-Run

A dry-run is an essential feature in bulk actions. It simulates the execution of the action without actually making any changes to the data. This allows the user to test and verify the action before executing it on the actual data.

* **Dry-run mode**: A checkbox or toggle button is available to enable dry-run mode.
* **Simulated execution**: The action is executed on a temporary copy of the data, without making any actual changes.

### Rollback Path

A rollback path is a critical feature in bulk actions. It allows the user to revert back to the original state of the data after executing the action.

* **Rollback button**: A button is available to rollback the changes made by the action.
* **Rollback history**: A history of previous actions is maintained, allowing the user to roll back to any previous state.

### Throttling

Throttling is a feature that prevents the bulk action from executing too frequently or quickly. This is essential to prevent accidental or malicious data modification.

* **Timeout**: A timeout is set to prevent the action from executing too quickly.
* **Rate limit**: A rate limit is set to prevent the action from executing too frequently.
* **Queue**: A queue is used to limit the number of concurrent executions of the action.
