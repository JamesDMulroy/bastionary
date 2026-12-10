**Architecture Decision Record (ADR)**
**RADIUS authentication -- not implemented**

# Status (Proposed)
* Proposed by: [Your Name]
* Date: [Date]
* Status: Not Implemented

## Context
Bastionary, our web-based tool for building and managing machine learning models, requires an authentication mechanism to ensure secure access to user accounts. RADIUS (Remote Authentication Dial-in User Service) is a common protocol for network access control. Implementing RADIUS in Bastionary would provide a robust and widely accepted method for authenticating users.

## Decision
Due to the complexity and overhead required to implement RADIUS in our architecture, and considering the trade-offs with other authentication options, we have decided not to implement RADIUS at this time.

## Consequences
This decision will lead to:
* Delayed adoption of RADIUS authentication for now, but we will continue to monitor and evaluate its feasibility for future releases.
* Potential security vulnerabilities due to not implementing a well-known and widely adopted authentication protocol.
* Alternative authentication mechanisms to be investigated and implemented in the short-term.

## Alternatives
We considered the following alternatives:
* OAuth2: A widely adopted authorization framework for APIs, but it might not provide the same level of security as RADIUS.
* JWT-based authentication: A simple and fast way to authenticate users, but it might not provide the same level of control and security as RADIUS.
* OpenID: Another widely adopted authentication mechanism, but it has its own set of complexities and trade-offs.
