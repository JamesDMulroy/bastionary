**Bastionary CLI Reference**
=====================

### Overview

Bastionary is a command-line tool that helps you create, manage and monitor bastion instances.

### Subcommands

### bastionary init

Create a new bastion instance

*   **Usage:** `bastionary init [flags...]`
*   **Flags:**
    +   `--namespace`: specify the Kubernetes namespace to create the bastion in.
    +   `--name`: the name of the bastion instance.
    +   `--image`: specify the container image to use for the bastion instance.
    +   `--port`: the port to expose for the bastion instance.
    +   `--environment`: specify the environment variables for the bastion instance.
*   **Example:**

    ```bash
bastionary init --namespace default --name my-bastion --image my-image:latest --port 8080

### bastionary start

Start a bastion instance

*   **Usage:** `bastionary start [flags...]`
*   **Flags:**
    +   `--name`: the name of the bastion instance to start.
    +   `--port`: the port to expose for the bastion instance.
*   **Example:**

    ```bash
bastionary start --name my-bastion --port 8080

### bastionary stop

Stop a bastion instance

*   **Usage:** `bastionary stop [flags...]`
*   **Flags:**
    +   `--name`: the name of the bastion instance to stop.
*   **Example:**

    ```bash
bastionary stop --name my-bastion

### bastionary status

Get the status of a bastion instance

*   **Usage:** `bastionary status [flags...]`
*   **Flags:**
    +   `--name`: the name of the bastion instance to get the status for.
*   **Example:**

    ```bash
bastionary status --name my-bastion

### bastionary update

Update a bastion instance

*   **Usage:** `bastionary update [flags...]`
*   **Flags:**
    +   `--name`: the name of the bastion instance to update.
    +   `--image`: specify the container image to use for the bastion instance.
    +   `--environment`: specify the environment variables for the bastion instance.
*   **Example:**

    ```bash
bastionary update --name my-bastion --image my-new-image:latest --environment my-new-env

### bastionary delete

Delete a bastion instance

*   **Usage:** `bastionary delete [flags...]`
*   **Flags:**
    +   `--name`: the name of the bastion instance to delete.
*   **Example:**

    ```bash
bastionary delete --name my-bastion

### bastionary logs

Get the logs of a bastion instance

*   **Usage:** `bastionary logs [flags...]`
*   **Flags:**
    +   `--name`: the name of the bastion instance to get the logs for.
    +   `--since`: the time range to get the logs for.
*   **Example:**

    ```bash
bastionary logs --name my-bastion --since 1h

### bastionary exec

Run a command in a bastion instance

*   **Usage:** `bastionary exec [flags...]`
*   **Flags:**
    +   `--name`: the name of the bastion instance to run the command in.
    +   `--command`: the command to run in the bastion instance.
*   **Example:**

    ```bash
bastionary exec --name my-bastion --command "ls -l /opt"
