## Unit-Testing
### Overview

Unit-testing is a testing philosophy in which each unit of code is tested in isolation. In the context of our project, this means testing individual components and functions to ensure they behave as expected. 

### Philosophy

- **Single-Responsibility Principle** (SRP): A unit should only have one reason to change. If we follow this principle, our code will be easier to test and maintain.
- **Test Data Factory (TDF)**: Instead of creating and maintaining a large amount of test data, we can use a factory to generate it for us.
- **Mocking**: Mocking is used to isolate dependencies in our code.

### Runner Choice

We will use the `unittest` test runner for unit testing.

### File Layout

Our tests will follow the following structure:
tests/
__init__.py
test_[module_name]_test.py
test_data.py
fixtures.py

### Mocking

We will use the `unittest.mock` module from the Python standard library for mocking.

### Test Data

We will use a Test Data Factory (TDF) to generate test data for our tests.

### Coverage Target

Our goal is to have 100% coverage of our code.
