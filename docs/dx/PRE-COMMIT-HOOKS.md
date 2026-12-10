`-HIDE
# PRE-COMMIT-HOOKS.md

### Overview

These are custom hooks that run before a commit is made, allowing us to enforce our project's quality and consistency standards.

### Hooks

#### 1. lint

*   **Purpose:** Run the lint tool on the project code.
*   **Implementation:** `./lint.sh`
*   **Runs on:** Every commit

#### 2. typecheck

*   **Purpose:** Run the type checker to catch any type errors in the code.
*   **Implementation:** `./typecheck.sh`
*   **Runs on:** Every commit

#### 3. format

*   **Purpose:** Format the code according to our project's coding style.
*   **Implementation:** `./format.sh`
*   **Runs on:** Every commit

#### 4. test-impacted

*   **Purpose:** Run tests for impacted code.
*   **Implementation:** `./test_impacted.sh`
*   **Runs on:** Every commit

### Configuration

These hooks are configurable through the `.pre-commit-config` file.
