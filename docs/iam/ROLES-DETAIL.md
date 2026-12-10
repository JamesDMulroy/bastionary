# ROLES-DETAIL
## Overview

### Table of Contents

1. [Role Naming](#roles-naming)
2. [Scope](#scope)
3. [Lifecycle](#lifecycle)
4. [Automated Review](#automated-review)

### Role Naming

| Role Name | Description |
| --- | --- |
| `@iam/ROLES-DETAIL/role1` | High-level role name with details |
| `@iam/ROLES-DETAIL/role2` | High-level role name with details |

### Scope

*   The scope of this document outlines the guidelines for naming roles within the system.
*   It provides a framework for creating and managing roles across the application.
*   The scope includes:

    1.  Role naming conventions
    2.  Role hierarchy
    3.  Role relationships

### Lifecycle

| Phase | Description |
| --- | --- |
| Creation | Create a new role |
| Update | Update an existing role |
| Deletion | Delete a role |

### Automated Review

*   Automated review will be performed using code analysis tools to check for:
    1.  Code consistency
    2.  Role naming conventions
    3.  Role scope and relationships

    *   Tools used: sonarqube, checkstyle, etc. 
    *   Frequency: daily, weekly, bi-weekly

### Example

*   Here are some examples of roles and their details:

    ```markdown
    # Role 1
    ## Role 1 Description
    *   This is a high-level role name with details.
    *   It has a specific scope and relationships with other roles.
    *   It is subject to automated review and updates.

    # Role 2
    ## Role 2 Description
    *   This is another high-level role name with details.
    *   It has a specific scope and relationships with other roles.
    *   It is subject to automated review and updates.
    ```
