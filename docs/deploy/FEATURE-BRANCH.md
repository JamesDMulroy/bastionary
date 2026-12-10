# Feature Branches

## Overview

Feature branches are used to isolate and manage changes for individual features or bug fixes. They are used to deploy changes to a specific feature branch only, and then merge the changes back into the main branch.

## Workflow

1. **Create a new feature branch**: Create a new branch with a name that includes the feature name, e.g. `feat/feature-123`. The new branch should be based off the main branch.
```bash
git checkout -b feat/feature-123 main
2. **Develop and test the feature**: Make changes and test the feature on the feature branch. Make sure to keep the main branch up-to-date with the latest changes from the feature branch.
```bash
# Merge changes from main into the feature branch
git merge -no-commit --dry-run main
3. **Request for review**: Once the feature is complete and tested, submit a pull request to the main branch for review.
4. **Deploy to ephemeral environment**: Deploy the feature to the ephemeral environment for review and testing.
```bash
# Create a new ephemeral environment
docker-compose up -d
5. **Cost guard**: Set up a cost guard to track and report on the cost of the feature.
```bash
# Set up cost guard
cost-guard --branch feat/feature-123 --environment ephemeral
6. **Review and merge**: Review and merge the feature into the main branch.
7. **Remove ephemeral environment**: Remove the ephemeral environment once the feature is merged into the main branch.

## Example Use Case

Feature: Add a new API endpoint to retrieve user data.

* Create a new feature branch: `feat/api-user-data`
* Develop and test the feature: Make changes and test the endpoint.
* Request for review: Submit a pull request to the main branch for review.
* Deploy to ephemeral environment: Deploy the feature to the ephemeral environment.
```bash
# Create a new ephemeral environment
docker-compose up -d
* Cost guard: Set up a cost guard to track and report on the cost of the feature.
```bash
# Set up cost guard
cost-guard --branch feat/api-user-data --environment ephemeral
* Review and merge: Review and merge the feature into the main branch.
* Remove ephemeral environment: Remove the ephemeral environment once the feature is merged into the main branch.
```bash
# Remove ephemeral environment
docker-compose down
