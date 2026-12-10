# ISOLATION-TESTS

## Purpose

This test suite is part of the AppBastionary test suite.

## Automated nightly run

This test suite is meant to run automatically on a nightly basis to catch regressions and other issues.

## Description

This test suite contains adversarial cross-tenant tests. This type of test suite checks that the app behaves as expected when two or more tenants are used simultaneously.

## Test cases

- Test case 1: Tenant 1 and Tenant 2 are used simultaneously.
- Test case 2: Tenant 1 is used, then Tenant 2 is used.
- Test case 3: Tenant 2 is used, then Tenant 1 is used.
- Test case 4: Tenant 1 and Tenant 2 are used with different configurations.
- Test case 5: Tenant 1 and Tenant 2 are used with different permissions.

## Test scenarios

1.  **Scenario 1:** Tenant 1 and Tenant 2 are used simultaneously.
    *   **Step 1:** Run the test with both tenants running at the same time.
    *   **Expected result:** Theประก app behaves as expected with both tenants.
2.  **Scenario 2:** Tenant 1 is used, then Tenant 2 is used_goals.
    *   **Step 1:** Run the test with Tenant 1.
    *   **Step 2:** Run the test with Tenant 2.
    *   **Expected result:** The app behaves as expected with each tenant.
3.  **Scenario 3:** Tenant 2 is used, then Tenant 1 is used.
    *   **Step 1:** Run the test with Tenant 2.
    *   **Step 2:** Run the test with Tenant 1.
    *   **Expected result:** The app behaves as expected with each tenant.
4.  **Scenario 4:** Tenant 1 and Tenant 2 are used with different configurations.
    *   **Step 1:** Run the test with Tenant 1.
    *   **Step 2:** Run the test with Tenant 2 and a different configuration.
    *   **Expected result:** The app behaves as expected with each tenant and configuration.
5.  **Scenario 5:** Tenant 1 and Tenant 2 are used with different permissions.
    *   **Step 1:** Run the test with Tenant 1 and a specific permission.
    *   **Step 2:** Run the test with Tenant 2 and a different permission.
    *   **Expected result:** The app behaves as expected with each tenant and permission.
