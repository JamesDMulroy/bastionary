# DAY 2: Building on What You've Learned
================================

## Getting Started
---------------

*   [Getting Started Tutorial](getting-started/tutorial)
*   [Bastionary Getting Started Guide](getting-started/GETTING-STARTED.md)

## Common Workflows
-------------------

### Step 1: Creating a New Project
--------------------------------

*   Create a new project using your preferred method.
*   Run `bastion init` to initialize the project.
*   Create a new file called `bastion.yml` in the project root.

### Step 2: Defining a Model
---------------------------

*   Define a new model in the `bastion.yml` file.
*   Use the `--model` flag to generate the model's schema.

### Step 3: Defining a View
-------------------------

*   Define a new view in the `bastion.yml` file.
*   Use the `--view` flag to generate the view's schema.

### Step 4: Running the Workflows
------------------------------

*   Run `bastion workflows` to generate the workflows.
*   Verify the generated workflows.

### Step 5: Running a Specific Workflow
----------------------------------

*   Run `bastion workflows --workflow-name=<name>`.
*   Verify the generated workflow.

## Integrating with Bastion
-------------------------

*   Integrate Bastion with your project's `docker-compose.yml` file.
*   Update your project's `docker-compose.yml` file to include Bastion.
*   Run `docker-compose up` to start the services.

## Common Issues
--------------

*   [Troubleshooting Guide](troubleshooting/troubleshooting)
