# BLUE-GREEN-DEPLOYMENT DETAIL

## Overview
This document outlines the steps and considerations for a blue-green deployment of the Bastionary application.

## Steps

### BLUE-GREEN Deployment

1. **Create a new environment**
	* Create a new environment for the blue-green deployment (e.g. `env-blue`).
	* Make sure the new environment has the same configuration as the current production environment (e.g. same database, caching, etc.).
2. **Build and deploy the new version**
	* Build the new version of the Bastionary application in the blue environment.
	* Deploy the new version to the blue environment.
3. **Verify the new version**
	* Verify that the new version is working correctly in the blue environment.
	* Make sure there are no errors or issues.
4. **Swap to blue**
	* Update DNS to point to the blue environment.
	* Wait for a short period of time (e.g. 1 minute) to allow for any potential DNS propagation.
	* Update the load balancer to point to the blue environment.
5. **Monitor and verify**
	* Monitor the application in the blue environment for any issues or errors.
	* Verify that the application is functioning as expected.

### BLUE-GREEN Deployment Considerations

* **DB Migration**
	+ The database migration will be done in the blue environment first.
	+ Make sure to update the database schema in the blue environment before swapping to the new version.
* **Cutover**
	+ The cutover process will be done at the end of the day to avoid any disruption to users.
* **Overlap**
	+ The overlap window will be set at 1 minute to allow for any potential issues.
* **Drainage**
	+ Drainage will be done manually by the DevOps team in case of any issues.

## DNS-cutover vs LB-cutover

* **DNS-cutover**
	+ DNS will be updated to point to the new environment before the load balancer.
	+ This will allow for faster propagation of the change.
* **LB-cutover**
	+ The load balancer will be updated to point to the new environment after the DNS propagation.
	+ This will allow for a more controlled rollout of the change.
