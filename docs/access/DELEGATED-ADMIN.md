**Delegated Admin**
================

### Overview

Delegated admin allows administrators to grant specific levels of access to other users within an organization, effectively delegating admin tasks.

### Features

- **Sub-Organization Admin Scopes**: Allow admins to grant access to specific sub-organizations within a parent organization.
- **Audit Logging**: Track all changes made by delegated admins, including:
  - Creation and modification of users and user roles
  - Changes to sub-organization settings
  - Any other relevant admin actions

### Configuration

To enable delegated admin for an organization:

1. Navigate to the organization's settings page
2. Click on "Delegated Admin" tab
3. Select the sub-organization(s) you want to grant access to
4. Define the scope of access for each sub-organization using a combination of the following:
	* `read_only` for read-only access
	* `read_write` for read and write access
	* `create` for create access
	* `delete` for delete access
5. Save the changes to enable delegated admin for the selected sub-organizations

### Example Use Cases

* Grant a team lead in a sub-organization `read_write` access to the sub-organization's settings and users, but not to parent organization settings or users
* Grant a manager `read_only` access to the sub-organization's finances and reports, but not to settings or users
