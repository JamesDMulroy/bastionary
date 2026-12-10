# Python-Rules
## Overview

This document describes the rules for the Python code quality and style in the Bastionary project.

## Table of Contents

* [General Rules](#general-rules)
* [Type Hinting](#type-hinting)
* [Type Hints for Functions](#type-hints-for-functions)
* [Docstrings](#docstrings)

## General Rules

* Code should be written in a way that is clear and concise.
* Use the [Google Python Style Guide](https://google.github.io/styleguide/) as a base for formatting and naming conventions.
* Code should be compatible with Python 3.8 and 3.9.
* No magic numbers, use named constants instead.
* No magic strings, use named strings instead.
* Avoid using `print` for debugging, use `logging` module instead.
* Avoid using `import *` for imports, use only necessary imports.
* Avoid using `global` keyword, use closures instead.
* Avoid using `eval`, `exec` and `execv` functions.

## Type Hinting

* Type hints for function parameters and return types should be used.
* Type hints should follow the type hinting style from the PEP 484 (Python Type Hints).

## Type Hints for Functions

* Type hints for function parameters should be used to specify the type of the argument.
* Type hints for return types should be used to specify the return type of the function.
* Function signature should be in the format `function_name(param: type) -> return_type`

## Docstrings

* Docstrings should be written in RST format.
* Docstrings should be placed just after the function definition.
* Docstrings should have at least one blank line between the docstring and the function definition.
* Docstrings should describe the purpose and behavior of the function.
* Docstrings should be written in the imperative mood.
* Docstrings should not contain links to external documentation.
