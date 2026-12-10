# Testing with Lighthouse, Web Vitals and Regression Alarms

## Purpose

This document describes how to set up testing for Perf, Lighthouse and Web Vitals and how to trigger regressions in the dashboard when the score changes.

## Requirements

* Node.js
* Lighthouse
* ChromeDriver

## Steps to set up Lighthouse testing

### 1. Install Lighthouse CLI

* Follow the instructions on the [Lighthouse website](https://github.com/GoogleChrome/lighthouse#installation) to install Lighthouse.

### 2. Run Lighthouse

* Run Lighthouse on your project with the following command to get a report in JSON format:
  ```bash
  npx lighthouse http://localhost:8000/ --output json --no-screenshot --only-groups perf
  ```
* Note: This command runs Lighthouse only on the `perf` group (Performance)

### 3. Create a CI/CD script to run Lighthouse and collect the results

* You can use a tool like GitHub Actions to set up a script that runs Lighthouse and collects the results.
* Create a new GitHub Actions workflow with a script that runs the following command:
  ```json
  - name: Lighthouse testing
    displayName: Lighthouse testing
    run: npx lighthouse http://localhost:8000/ --output json --no-screenshot --only-groups perf
  ```

### 4. Create a Web Vitals script

* Create a new GitHub Actions workflow with a script that collects Web Vitals data.
* Create a new file named `web-vitals.yml` with the following contents:
  ```yaml
  name: Web Vitals testing
  displayName: Web Vitals testing
  env:
    - name: BROWSERWSEndpoint
      value: https://example.com/web-vitals-endpoint
  steps:
    - name: Set up environment
      env: opa: https://example.com/web-vitals-endpoint
      run: |
        curl -X POST -H "Content-Type: application/json" -d '{
          "browserInfo": {
            "name": "Your Browser Name"
          },
          "metrics": {
            "rtt": 123
          }
        }' $opa
    - name: Collect Web Vitals data
      run: |
        curl -X GET $opa/collect
  ```

### 5. Create a regression script

* Create a new GitHub Actions workflow with a script that checks for regressions.
* Create a new file named `regression.yml` with the following contents:
  ```yaml
  name: Regression testing
  displayName: Regression testing
  env:
    - name: BROWSERWSEndpoint
      value: https://example.com/web-vitals-endpoint
  steps:
    - name: Set up environment
      env: opa: https://example.com/web-vitals-endpoint
      run: |
        curl -X POST -H "Content-Type: application/json" -d '{
          "browserInfo": {
            "name": "Your Browser Name"
          },
          "metrics": {
            "rtt": 123
          }
        }' $opa
    - name: Check for regressions
      run: |
        curl -X GET $opa/collect
  ```

### 6. Trigger a test

* To trigger a test, you can use the following command:
  ```bash
  curl -X POST -H "Content-Type: application/json" -d '{
    "browserInfo": {
      "name": "Your Browser Name"
    },
    "metrics": {
      "rtt": 123
    }
  }' $opa
  ```

### 7. Check the test results

* To check the test results, you can use the following command:
  ```bash
  curl -X GET $opa/collect
  ```
  The output should show you the results of the Lighthouse and Web Vitals tests.
