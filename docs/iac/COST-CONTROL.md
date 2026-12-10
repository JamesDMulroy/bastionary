## COST-CONTROL.md
### Cost Control Overview

*   **Per-Resource Cost Tags**

    Add a tag to resources to track and control costs.

    *   **Tag Format:** `cost: <amount>`
    *   **Example:** `cost: 100`

    This tag is used to track and control costs for each resource.

    | Tag Value | Description |
    | --- | --- |
    | `cost` | The cost of the resource |

### Budget Alarms

Set a budget for your application and receive notifications when costs are exceeded.

*   **Budget Format:** `budget: <amount>`
*   **Example:** `budget: 500`

    This configuration will check if the sum of all cost tags exceeds the given budget and log an alarm if it does.

*   **Alarm Format:** `alarm: <threshold>`

    Set a threshold for when the alarm should trigger and the maximum allowed cost before the alarm is raised.
*   **Example:** `alarm: 90`

    *   **Alarm Log Format:** `log: <level>`

    Set the logging level for the alarm.
*   **Example:** `log: ERROR`

    *   **Alarm Message Format:** `message: <message>`

    Set the message to display when the alarm is triggered.
*   **Example:** `message: "Costs have exceeded the budget"`

### Cleanup Automation

*   **Cleanup Interval:** `interval: <time>`

    Set the interval at which the cleanup should run.
*   **Example:** `interval: 1h0m0s`

### Cleanup

*   **Cleanup Format:** `cleanup: <action>`

    Set the action to perform when the cleanup runs.
*   **Example:** `cleanup: DELETE`

    *   **Cleanup Options:**

    *   **`all`:** Delete all resources with cost greater than or equal to the budget.
    *   **`none`:** Do nothing.
    *   **`EXISTS`:** Only delete resources that exist.
    *   **`NONZERO`:** Only delete resources with non-zero cost.

### Example Configuration

```yml
budget: 1000
alarm: 90
log: ERROR
message: "Costs have exceeded the budget"
interval: 1h0m0s
cleanup: DELETE
