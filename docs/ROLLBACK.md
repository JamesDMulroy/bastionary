# Rolling Back a Bad Deploy or Schema Change

## Introduction

Rolling back a bad deploy or schema change is an essential process to ensure data integrity and application stability. It's a delicate process that requires careful consideration of the application's current state and the potential consequences of rolling back.

## Step 1: Identify the Problem

*   **Time Estimate:** 15 minutes
*   **Description:**

    Identify the root cause of the issue and assess the impact on the application. Determine if the problem is related to a deploy or schema change.

## Step 2: Gather Information

*   **Time Estimate:** 30 minutes
*   **Description:**

    Collect information about the problematic deploy or schema change, including:

    *   The date and time of the deploy or schema change
    *   The affected features or tables
    *   Any relevant error messages or logs

## Step 3: Verify the Issue

*   **Time Estimate:** 30 minutes
*   **Description:**

    Verify that the issue is indeed related to the deploy or schema change by:

    *   Checking the application's logs for any errors or warnings
    *   Reviewing the schema change or deploy history

## Step 4: Roll Back the Deploy or Schema Change

*   **Time Estimate:** 60 minutes
*   **Description:**

    Roll back the deploy or schema change using the following steps:

    1.  **Identify the problematic deploy or schema change:**
        *   Review the schema change or deploy history to identify the problematic change
        *   Determine the previous version of the schema or deploy to roll back to
    2.  **Run the roll back script:**
        *   Run the roll back script to revert the schema change or deploy
        *   Use the following command format: `./roll_back.sh <schema/deploy_name> <version>`

        Example:
        `./roll_back.sh <schema_name> 1`
        `./roll_back.sh <deploy_name> 1`

    3.  **Verify the roll back:**
        *   Verify that the schema change or deploy has been successfully rolled back
        *   Review the application's logs for any errors or warnings

## Step 5: Update the Application

*   **Time Estimate:** 15 minutes
*   **Description:**

    Update the application to a stable state after rolling back the deploy or schema change.

## Example Files

*   **CLAUDE.md:** This file outlines the application's change history.
*   **FEATURES.md:** This file describes the application's features and their dependencies.
*   **ROLL_BACK.md:** This file outlines the process for rolling back a deploy or schema change.

## Example Use Cases

*   **Deploy Roll Back:**

    *   Deploy `1` to `1`:
        `./roll_back.sh <deploy_name> 1`
    *   Deploy `2` to `2`:
        `./roll_back.sh <deploy_name> 2`

*   **Schema Change Roll Back:**

    *   Schema change `1` to `1`:
        `./roll_back.sh <schema_name> 1`
    *   Schema change `2` to `2`:
        `./roll_back.sh <schema_name> 2`
