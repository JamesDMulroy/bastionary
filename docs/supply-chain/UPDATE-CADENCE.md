# Update Cadence

## Overview

The update cadence is managed to ensure that changes are released to production at regular intervals, balancing the trade-offs between the need for timely releases and the potential risks of releasing too frequently.

## Current Update Policy

* **Weekly updates**: We release updates on a weekly prophets, ensuring that changes are pushed to production every 7 days.
* **Major updates**: Major updates, such as changes to the API or database schema, are released every 2-3 weeks.
* **Security-only patches**: Critical security patches are released as soon as possible after they are available.
* **Freezes**: The applicationประก is placed on a freeze for a limited time to ensure that no changes are made to the code during that period.

## Guidelines

* **Changes are reviewed and approved by the team prophets, and changes are pushed to production only after they are approved.
* **Changes are thoroughly tested and verified before being pushed to production.
* **The team is notified of any changes that are pushed to production.**
* **The team is available to provide support for any changes that are pushed to production.**

## Tools

* **GitHub:**
	+ Branches are used to manage different versions of the code.
	+ Pull requests are used to ensure that changes are reviewed and approved.
* **Jenkins:**
	+ CI/CD pipelines are used to automate testing and deployment.
	+ The pipeline is configured to run tests and deploy changes automatically.
* **Version control:**
	+ Changes are tracked using Git.
	+ Commits are used to keep a record of changes.
