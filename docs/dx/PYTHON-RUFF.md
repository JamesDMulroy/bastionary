# Python Ruff Configuration

Ruff is a code analyzer tool that helps you keep your Python code clean and maintainable. Here is the Ruff configuration for this project:

## Ruff Config

Ruff configuration is defined in a file called `setup.cfg`, which is used by Ruff to understand your code's structure and style.

```ini
[DEFAULT]
black = True
flake8 = True
flake8-0.6 = True
isort = True
mypy = True
mypy_args = --non-interactive

## Selected Rule Sets

The following rule sets have been selected for use in this project:

### 1. Black

*   **Line length**: 88 characters
*   **Line ending**: Unix
*   **Use spaces for alignment**
*   **String quotes**: Single quotes
*   **Unicode characters**: True

### 2. Flack

*   **Check style**: True
*   **Check import order**: True

### 3. Flake8

*   **Check style**: True
*   **Check import order**: True

### 4. MyPy

*   **Check style**: True
*   **Check import order**: True

## Autoformat Policy

The autoformat policy is set to apply the following styles:

### 1. Black

*   **Line ending**: Unix
*   **Use spaces for alignment**
*   **String quotes**: Single quotes
*   **Unicode characters**: True

Note that the autoformat policy for Black is the same as the default configuration.

The Ruff configuration file is used to define the rules and style settings for your project. The selected rule sets are used to check the code style and structure. The autoformat policy is used to automatically apply the selected style settings to the code.
