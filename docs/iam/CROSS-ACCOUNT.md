# Cross-Account Role Assumption

This document outlines the process for assuming roles across accounts, including the necessary trust policies and audit considerations.

## Cross-Account Role Assumption

Cross-account role assumption is a feature that allows an IAM entity to assume roles in multiple AWS accounts. This can be useful for applications that need to access resources in multiple accounts, such as applications that need to access resources in multiple AWS accounts for their own operation.

### Trust Policies

To assume roles across accounts, the following trust policies must be in place:

*   The trusting account must have the `sts:AssumeRole` action enabled on the trusted role.
*   The trusted role must have the `sts:AssumeRole` action enabled on the trusted role.
*   The cross-account role assumption policy must be configured to allow the assumption of roles.

### Cross-Account Role Assumption Process

To assume a role across accounts, the following process must be followed:

1.  The user must have the necessary permissions to assume the role in the trusted account.
2.  The user must be in the trusted account.
3.  The user must provide the necessary credentials to assume the role.
4.  The user must call the `AssumeRole` API to assume the role.

### Audit Considerations

When assuming roles across accounts, the following audit considerations must be taken into account:

*   Audit logs must be enabled for both the trusting account and the trusted account.
*   The assumption of roles must be tracked and logged.
*   The roles that are assumed must be tracked and logged.
*   The permissions that are granted to the assumed role must be tracked and logged.

### Example Use Cases

Cross-account role assumption is useful in the following scenarios:

*   Applications that need to access resources in multiple AWS accounts.
*   Applications that need to access resources that are owned by other AWS accounts.
*   Developers that need to test and debug applications that access resources in multiple AWS accounts.

### Best Practices

*   Only assume roles when necessary and with minimal privileges.
*   Limit the privileges granted to the assumed role.
*   Monitor and track role assumptions to ensure security and compliance.
*   Use IAM to control and manage role assumptions.

Note: This document provides a general overview of cross-account role assumption. The specific requirements and process may vary depending on the use case and the specific AWS accounts involved. Consult the AWS documentation for more information on cross-account role assumption.
