# ADR: Bastionary iOS Native App (Swift/SwiftUI) Implementation
## Status: Proposed

## Context
Bastionary is a mobile app that relies on the existence of a native iOS app implementation. The current implementation is missing, and the alternative is to create a web-based solution using web-push APIs. However, this would lead to a less native user experience and potential security concerns due to the use of web-based APIs.

## Decision
Implement a native iOS app using Swift and SwiftUI, ensuring a seamless user experience and improved security. The native app will be responsible for handling critical functionality, such as push notifications, while maintaining backwards compatibility with the existing web-based solution.

## Consequences
Pros:
* Improved user experience
* Enhanced security due to native implementation
* Simplified maintenance and updates

Cons:
* Additional complexity in implementation and maintenance
* Higher development and maintenance costs

## Alternatives
* Web-based solution using web-push APIs
* Use of third-party libraries to integrate existing web-based solutions
* Deferring the implementation of the native app until a later date, which may lead to further technical debt and user dissatisfaction.
