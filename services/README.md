Purpose
================

Bastionary is a modular, open-source framework for building and deploying machine learning models and data pipelines. It is designed for production environments where reliability, maintainability, and reproducibility are paramount.

Module Index
------------

The following modules are included in the Bastionary framework:

* `data`: Data ingestion, preprocessing, and manipulation utilities.
* `models`: Model building and training utilities.
* `pipelines`: Data pipeline management and execution utilities.
* `utils`: Miscellaneous utility functions.

Conventions
------------

* All module names are lowercase and use underscores for separation.
* Function names are also lowercase and use underscores for separation.
* Variable names are snake_case.
* All commit messages follow the Conventional Commits specification.
* All code follows the 80-character line length limit.
* All code uses type hints.

Adding a Module
--------------

1. Create a new folder within the `app/services` directory for your module.
2. Add a `__init__.py` file with a comment describing the module's purpose and function.
3. Create a `main.py` file with the module's main functionality.
4. Add any additional files and subfolders as needed.
5. Commit and push the changes to the repository.
