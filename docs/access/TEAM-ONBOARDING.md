**TEAM ONBOARDING PROCESS**
=========================

**Step 1: Setup**
---------------

To get started with the team onboarding process, you will need to complete the following steps:

*   Create a new directory for the team's onboarded resources
*   Create a new file called `team-onboarding.yml` in the root directory with the following content:

```yml
team:
  name: Your Team Name
  description: Your Team Description
  members:
    - name: John Doe
      email: john.doe@example.com
      role: Team Member
      onboarded: false
    - name: Jane Doe
      email: jane.doe@example.com
      role: Team Member
      onboarded: false

**Step 2: First-Admin Setup**
---------------------------

*   Create a new file called `first-admin.yml` in the root directory with the following content:

```yml
first-admin:
  name: First Admin Name
  email: first-admin@example.com
  role: Team Lead
  onboarded: true
  projects:
    - project1
    - project2

**Step 3: Team-Template Imports**
-------------------------------

*   Create a new file called `team-template.yml` in the root directory with the following content:

```yml
team-template:
  description: Team template description
  members:
    - name: Team Member 1
      email: team-member-1@example.com
      role: Team Member

**Step 4: SAML/SCIM Bootstrap**
------------------------------

*   Run the following command to bootstrap the SAML/SCIM module:

```bash
saml/scim bootstrap --team-name your_team_name

Replace `your_team_name` with the actual name of your team. This will create the necessary configurations for the SAML/SCIM module.
