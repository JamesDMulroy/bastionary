# Purpose
This directory contains various modules used by the apps/web/src application. The purpose of these modules is to provide a set of reusable components and utilities for building web applications using Python.

# Module index
## models
- `models/__init__.py`: Initialization for the models module.
## services
- `services/__init__.py`: Initialization for the services module.
- `services/email.py`: Service class for sending and receiving emails.
## utilities
- `utilities/__init__.py`: Initialization for the utilities module.
- `utilities/helpers.py`: Helper functions for general-purpose utilities.
- `utilities/validators.py`: Validator classes for validating user input.

# Conventions
- All modules have an `__init__.py` file to avoid importing the module as a package.
- Modules and functions follow PEP 8 conventions for naming and formatting.
- Use type hints and docstrings to document functions and methods.
- Follow the "explicit is better than implicit" principle.

# Adding a module
- Create a new directory within the lib folder for the new module.
- Create an `__init__.py` file and an initial `__main__.py` file in the new directory.
- Write the necessary code to provide the desired functionality.
- Update the `app/src/lib/__init__.py` file to import the new module.
- Add a reference to the new module in the `app/src/__init__.py` file.
