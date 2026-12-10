# CODEREVIEW-RITUALS

**Code Review Rituals**
======================

### Table of Contents

1. [Review Checklist](#review-checklist)
2. [SLA Review](#sla-review)
3. [Nit vs Blocking Comments](#nit-vs-blocking-comments)
4. [Owner-Required Paths](#owner-required-paths)

### Review Checklist

- **Before Review**:
  - Check if the code is up-to-date.
  - Review code comments and ensure they explain complex parts.
  - Ensure code style consistency with coding standards.
  - Run unit and integration tests if applicable.

- **During Review**:
  - Identify areas of improvement and potential edge cases.
  - Suggest changes for improvement and discuss with team.
  - Review performance and ensure efficient use of resources.

- **After Review**:
  - Document all changes and new knowledge.
  - Verify the codebase is up-to-date with the changes.
  - Ensure the changes are properly tested and validated.
  - Close the review and update code reviews documentation.

### SLA Review

- **Review Scope**:
  - Review code for performance issues.
  - Check if the code meets the agreed upon standards and guidelines.

- **Review Frequency**:
  - Review should be done at least once a month.
  - Review can be done at any time if needed.

### Nit vs Blocking Comments

- **Nit (Not Insigificant)**:
  - Minor improvements or suggestions.
  - Should not block the code from being merged.
  - Should be addressed after merge.

- **Blocking Comments**:
  - Major issues that prevent code from being merged.
  - Should be addressed before merge.

### Owner-Required Paths

- **Owner Path 1: Path to Code**
  - The reviewer should have the path to the codebase and all related documentation.
  - The reviewer should be able to reproduce and build the code if needed.

- **Owner Path 2: Path to Tests**
  - The reviewer should be able to run the tests and reproduce test failures.
  - Tests should be up-to-date and relevant to the code being reviewed.

- **Owner Path 3: Path to Documentation**
  - The reviewer should be able to access all related documentation including comments and logs.
  - The reviewer should have the knowledge to write and understand the documentation.
