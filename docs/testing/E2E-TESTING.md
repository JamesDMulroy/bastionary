**Test Framework**
================

The testing framework of choice for Bastionary is Jest.

**End-to-End Testing**
-----------------------

End-to-end testing is done using `playwright`. The following test files can be found in `docs/testing/E2E-TESTING.md`:

*   **E2E-TESTING.md**: Contains the instructions and code to write and run end-to-end tests.

**Page Object Model**
-------------------

The page object model is used to define the interaction points for the application. The file `docs/pages/page-object-model.md` contains information on how to use the page object model.

**Flake Budget**
----------------

Flake budget is used to define the acceptable rate of flaky tests. The current flake budget is 0 (all tests should pass).

**CI Sharding**
---------------

CI sharding is not currently used.

**CI/CD Configuration**
-------------------------

CI/CD configuration is handled by Maestro. The configuration can be found in `docs/ci-cd/maestro.md`.
