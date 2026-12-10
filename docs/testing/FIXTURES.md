# FIXTURES.md
## Fixture Data Layout

### Overview

This document outlines the conventions for laying out data in fixtures used for testing in our application.

### Fixture Naming

Fixtures should be named in the format of `module__fixture_type__fixture_name`, e.g. `users__users_list`

### Fixture Scope

Fixtures can be scoped at different levels:

* **Model**: Fixtures that test specific models. These are scoped to a specific model and can be used to test that model's behavior.
* **Controller**: Fixtures that test specific controllers. These are scoped to a specific controller and can be used to test that controller's behavior.
* **View**: Fixtures that test specific views. These are scoped to a specific view and can be used to test that view's behavior.

### Parallel Test Safe Pattern

When creating fixtures for our application, we should always use the **parallel_test_safe** pattern to ensure that our fixtures are isolated and do not interfere with each other's behavior. This can be achieved by using the `parallel_run()` decorator in our test class.

import pytest
from tests import parallel_run

@parallel_run()
class TestMyFixture:
    # Fixture setup and teardown methods go here

By following this convention, we can rest assured that our fixtures will be executed in isolation and not cause any unexpected behavior in our tests.
