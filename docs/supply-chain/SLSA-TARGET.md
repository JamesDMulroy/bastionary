# SLSA Level Comparison and Gaps
================================

## Current vs. Target SLSA Levels
-----------------------------

| Criteria | Current SLSA Level | Target SLSA Level | Gap |
| --- | --- | --- | --- |
| 1. [1.1.1 - Source Code] | 4 | 4 | 0 |
| 1.1.2 - Build Process | 4 | 4 | 0 |
| 1.2 - Binary Build | 4 | 4 | 0 |
| 1.3 - Binary Build and Deployment | 4 | 4 | 0 |
| 1.4 - Release Process | 3 | 4 | 1 |
| 1.5 - Release Candidate Testing | 3 | 4 | 1 |
| 1.6 - Deployment and Rollback | 3 | 4 | 1 |
| 1.7 - User Feedback | 4 | 4 | 0 |
| 2. [2.1 - Continuous Integration] | 4 | 4 | 0 |
| 2.2 - Continuous Build | 4 | 4 | 0 |
| 2.3 - Continuous Deployment | 4 | 4 | 0 |
| 2.4 - Continuous Quality Measurement | 4 | 4 | 0 |
| 2.5 - Continuous Learning | 4 | 4 | 0 |
| 3. [3.1 - Change Request] | 4 | 4 | 0 |
| 3.1.2 - Change Review | 4 | 4 | 0 |
| 3.2 - Change Review (Automated) | 4 | 4 | 0 |
| 3.3 - Change Management | 4 | 4 | 0 |
| 3.4 - Change Management (Automated) | 4 | 4 | 0 |
| 3.5 - Change Validation | 4 | 4 | 0 |
| 4. [4.1 - Release] | 4 | 4 | 0 |
| 4.1.1 - Release Planning | 4 | 4 | 0 |
| 4.2 - Release Preparation | 4 | 4 | 0 |
| 4.3 - Release Execution | 4 | 4 | 0 |
| 4.4 - Release Review | 4 | 4 | 0 |
| 5. [5.1 - Build and Deployment] | 4 | 4 | 0 |
| 5.1.1 - Build and Deployment Planning | 4 | 4 | 0 |
| 5.2 - Build and Deployment Review | 4 | 4 | 0 |
| 6. [6.1 - Continuous Improvement] | 4 | 4 | 0 |

## ETAs and Attestation Generator
---------------------------------

The following tables represent Expected Time to Achieve (ETA) for each criterion and the attestation generator for each step:

| Criteria | Current SLSA Level | Target SLSA Level | ETA (Days) | Attestation Generator |
| --- | --- | --- | --- | --- |
| 1.4 - Release Process | 3 | 4 | 30 | [Code Coverage](https://github.com/...) |
| 1.5 - Release Candidate Testing | 3 | 4 | 20 | [Automated Test Results](https://github.com/...) |
| 1.6 - Deployment and Rollback | 3 | 4 | 15 | [Deployment Checklist](https://github.com/...) |
| 2.4 - Continuous Quality Measurement | 4 | 4 | 0 | [SonarQ](https://github.com/...) |
| 3.1.2 - Change Review | 4 | 4 | 0 | [Automated Code Review](https://github.com/...) |
