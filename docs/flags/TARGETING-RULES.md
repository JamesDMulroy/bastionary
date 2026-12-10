# TARGETING RULES

## Overview

Targeting rules are used to filter and order data in the application. They are based on flags, which are defined in the `flags` directory.

## Flag-Based Targeting Rules

Targeting rules can be defined as follows:

```yaml
# Example targeting rule
targeting_rules:
  name: my_rule
  flags:
    # Define the flags that this rule is based on
    flag1: true
    flag2: false
    flag3: true
  # Optional: define a description for the rule
  description: My targeting rule
  # Optional: define a weight for the rule (higher values give priority to this rule)
  weight: 1.0

## Environment-Based Override

Targeting rules can also be overriden based on environment variables. This can be achieved by defining a `env` section in the targeting rule file.

```yaml
# Example targeting rule with environment override
targeting_rules:
  name: my_rule
  flags:
    # Define the flags that this rule is based on
    flag1: true
    flag2: false
    flag3: true
  # Optional: define a description for the rule
  description: My targeting rule
  # Optional: define a weight for the rule (higher values give priority to this rule)
  weight: 1.0
  env:
    # Define the environment variable that this rule is overridden by
    my_env_var: my_value

## Dependency Graph

Targeting rules can also have dependencies between them. This can be achieved by defining a `depends_on` section in the targeting rule file.

```yaml
# Example targeting rule with dependencies
targeting_rules:
  name: my_rule
  flags:
    # Define the flags that this rule is based on
    flag1: true
    flag2: false
    flag3: true
  # Optional: define a description for the rule
  description: My targeting rule
  # Optional: define a weight for the rule (higher values give priority to this rule)
  weight: 1.0
  depends_on:
    # Define the rules that this rule depends on
    - rule1: true
    - rule2: true

This is not a complete list of all possible targeting rule configurations, but it should be enough to get started with.
