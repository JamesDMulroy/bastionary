# ADR-0019: IaC (Terraform/Pulumi/CDK) Tool

## Status

- [ ] Open
- [ ] In Progress
- [ ] Resolved

## Participants

* Jimmy

## Context

The team has been using a custom Terraform module for infrastructure as code management, but we need to evaluate alternative tools for IaC (Infrastructure as Code) that can provide better ergonomics and integration with our existing tooling.

## Decision

We will evaluate and implement the following tools for IaC:

* Pulumi: A cloud-agnostic and language-agnostic IaC platform that supports multiple programming languages and integrates well with AWS.
* Terraform: A popular and widely used IaC tool that supports multiple cloud platforms and integrates well with AWS.
* CDK: A AWS SDK for building cloud-agnostic IaC apps with Python, JavaScript, and C#.

## Options

We will evaluate the following options:

1. **Pulumi**: A cloud-agnostic and language-agnostic IaC platform.
2. **Terraform**: A popular and widely used IaC tool.
3. **CDK**: A AWS SDK for building cloud-agnostic IaC apps.

## Conclusion

After evaluating the options, we will implement Pulumi as the IaC tool due to its cloud-agnostic and language-agnostic capabilities, which will provide better ergonomics and integration with our existing tooling.

## Note

The team will provide feedback and metrics on the effectiveness of this tool and its integration with our existing tooling.
