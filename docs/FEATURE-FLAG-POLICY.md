# Feature Flags in Bastion

## When to Use a Flag

Feature flags are used to control the behavior of features within the application. They should be used when:

*   A feature is still in development and its behavior is subject to change.
*   A feature is being tested and needs to be turned off for production.
*   A feature has different behavior depending on the environment (e.g., testing, staging, production).
*   A feature needs to be enabled or disabled for specific users or groups.

## Naming

Feature flags should be named in a way that is descriptive and follows a consistent naming convention. For example:

*   `feature-flag-<feature-name>-<environment>`
*   `flag-<feature-name>-<environment>`

## Owner

The owner of a feature flag is responsible for:

*   Creating and maintaining the flag.
*   Documenting the purpose and behavior of the flag.
*   Deciding when to enable or disable the flag.

## Expiry/Cleanup Mandate

Feature flags should have an expiry date or a specific mandate for when they are no longer needed:

*   A flag should have a specific date when it is expected to be removed.
*   A flag should have a specific process for removing it when it is no longer needed.

## Default State

The default state of a feature flag should be:

*   Disabled by default for new features.
*   Enabled by default for features that are stable and widely adopted.

## Kill-Switch Tier

Feature flags should have a tier system for enabling and disabling:

*   Tier 0: Flag is disabled.
*   Tier 1: Flag is enabled for specific users or groups.
*   Tier 2: Flag is enabled for specific environments (e.g., testing, staging, production).
*   Tier 3: Flag is enabled for all users and environments.

## Example

flag-weather-forecast-production

This flag is used to control the weather forecast feature in the production environment.

## Related

*   [Documentation for Feature Flag Management](docs/feature-flag-management.md)
*   [How to Create a Feature Flag](docs/creating-a-feature-flag.md)
