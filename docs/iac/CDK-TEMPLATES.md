# CDK Template for Bastionary

This template provides a starting point for building a Bastionary application on AWS using the AWS CDK.
=====================================================

### Overview

Bastionary is a secure, scalable, and high availability infrastructure as a service (IaaS) platform built on top of AWS.

### Requirements

* AWS Account and Region configured
* AWS CLI and AWS CDK installed
* Basic knowledge of AWS and AWS CDK

### Getting Started

1. Install the AWS CDK:
	* Follow the instructions on the AWS CDK GitHub page to install the AWS CLI and CDK.
2. Clone this repository:
	* Clone the repository using `git clone https://github.com/your-account/CDK-TEMPLATES.git`
3. Update the `cdk.json` file:
	* Set the `app` name to the name of your application.
	* Update the `region` to your desired AWS Region.
	* Update the `stackName` to the name of your stack.
4. Build and deploy the application:
	* Run `cdk bootstrap your-stack-name`
	* Run `cdk deploy`

### Template Files

The following template files are included in this repository:

* `bastionary-stack.py`: This is the main CDK template file for your Bastionary application.
* `config.json`: This file contains the configuration settings for your application.
* `infrastructure-stack.yaml`: This file contains the infrastructure configuration for your application.
* `infrastructure-stack.py`: This file contains the infrastructure CDK stack.
* `iam-stack.py`: This file contains the IAM configuration for your application.

### Usage

To use this template, follow these steps:

1. Clone the repository and update the `cdk.json` file with your application name, Region, and stack name.
2. Build and deploy the application using the `cdk bootstrap` and `cdk deploy` commands.

### API Documentation

For API documentation, please refer to the `doc/api.md` file.

### Contributing

Contributions are welcome! Please submit pull requests and issues to this repository.

### License

This repository is licensed under the MIT License.

### Changelog

Please refer to the `CHANGELOG.md` file for the changelog.
