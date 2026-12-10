**DEPRECATION-POLICY.md**

# Deprecation Policy

## Overview

The Deprecation Policy outlines the process for deprecating features, APIs, and other parts of the app. The goal is to provide a clear and predictable way to handle deprecation, ensuring a smooth transition for users and maintainers.

## Deprecation Timeline

| Date | Event | Description |
| --- | --- | --- |
| 2023-02-15 | Deprecation Notice | Initial deprecation notice will be sent to users and maintainers. |
| 2024-02-15 | Feature removal | Feature will be removed from the app. |

## Header Signals

| Signal | Meaning |
| --- | --- |
| `@deprecated` | Indicate that a feature is deprecated. |
| `@breaking-change` | Indicate that a breaking change is made. |

## Sunset Notification

| Notification | Description |
| --- | --- |
| `Deprecation notice` | Sent to users and maintainers when a feature is deprecated. |
| `Breaking change` | Sent to users and maintainers when a breaking change is made. |

## Breaking-Change Definition

| Definition | Description |
| --- | --- |
| Breaking change | A change that removes or alters the behavior of a feature in a way that may cause existing code to stop working as expected. |
| Non-breaking change | A change that does not remove or alter the behavior of a feature. |
