# ADR 0005: Auth system

## Summary

The authentication system in Bastionary uses a combination of OAuth 2.0 and OpenID Connect (OIDC) to authenticate users.

## Why

The current authentication system has several issues, including:

*   **Limited support for external authentication**: The current system uses a limited number of external identity providers and does not support custom authentication providers.
*   **Insecure storage of user credentials**: User credentials are stored in plaintext, making them vulnerable to interception.
*   **Difficulty in managing user authentication sessions**: The current system uses a proprietary session management mechanism, which is difficult to understand and maintain.

## Alternatives

### Option 1: Use a standard OAuth 2.0 library

*   **Pros:**
    *   Easy to use and well-documented
    *   Many libraries available to simplify the process
*   **Cons:**
    *   May require additional dependencies
    *   May not support all desired features

### Option 2: Implement a custom OAuth 2.0 system

*   **Pros:**
    *   Customizable and flexible
    *   Can be optimized for specific needs
*   **Cons:**
    *   Requires significant development time and effort
    *   May introduce security vulnerabilities if not implemented correctly

## Migration Plan

1.  **Assess the current system:** Review the existing authentication system and identify its strengths and weaknesses.
2.  **Choose a migration approach:** Decide which option is best for Bastionary and create a plan for migration.
3.  **Implement the new system:** Implement the chosen authentication system and ensure it meets all requirements and security standards.
4.  **Test and evaluate:** Thoroughly test the new system and evaluate its performance and user experience.
5.  **Monitor and maintain:** Continuously monitor the new system and make necessary improvements.

## Conclusion

The decision to migrate the authentication system in Bastionary should be based on careful consideration of the pros and cons of each option. The chosen approach will depend on the specific needs and goals of the project. By following the migration plan, we can ensure a successful transition to a more secure, flexible, and user-friendly authentication system.
