**Feature Flags UI**

## Flag List

| Flag | Description |
| --- | --- |
| `featureFlagsEnabled` | Enables or disables the feature flags UI |
| `featureFlagsAutoApply` | Automatically applies feature flags to the application |
| `featureFlagsRolloutPercentage` | The percentage of users to roll out the feature to |

## Environment Toggle

| Flag | Description |
| --- | --- |
| `env:prod` | Enable the feature flags UI on production environment |
| `env:dev` | Enable the feature flags UI on development environment |
| `env:stg` | Enable the feature flags UI on staging environment |

## Percentage Rollout Knob

| Flag | Description |
| --- | --- |
| `rollout:percentage` | Roll out the feature to a certain percentage of users, e.g. `rollout:percentage:0.5` |

## History

The history of flag changes is stored in the following files:

| Flag | Description |
| --- | --- |
| `flag_history.json` | History of all flag changes |
