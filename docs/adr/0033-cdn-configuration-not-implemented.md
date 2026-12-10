# ADR-001: CDN Configuration not Implemented
## Status: Proposed

## Context
The current implementation of the Bastionary web application does not utilize a Content Delivery Network (CDN) for serving static assets. This results in slower page loads and increased latency for users due to the need to download assets from a remote server. The lack of a CDN has implications for performance, user experience, and scalability.

## Decision

* After evaluating the trade-offs, it has been decided that implementing a CDN is not a priority at this time.
* The team has opted to focus on other high-priority features and issues.
* This decision is based on the current technology stack and resource constraints.

## Consequences

* Users will continue to experience slower page loads and decreased performance.
* The need to download assets from a remote server will remain a bottleneck for the application's scalability.
* The lack of a CDN will limit the team's ability to scale the application efficiently.

## Alternatives

* Implementing a CDN would require significant changes to the current architecture and would add additional complexity.
* The team would need to consider additional factors such as cost, maintenance, and vendor lock-in.
* This ADR has been created to document the decision and provide a clear understanding of the trade-offs involved.
