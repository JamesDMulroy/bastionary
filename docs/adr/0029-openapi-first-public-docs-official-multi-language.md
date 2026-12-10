**ADR 0001: OpenAPI-first public docs + official multi-language SDKs**

## Status

Proposed

## Context

Bastionary is a software system with an auto-generated OpenAPI documentation. However, there is no versioned public API documentation portal for developers to explore. This ADR aims to formalize the decision for creating such a portal and accompanying official multi-language SDKs.

## Decision

We will create a publicly accessible API documentation portal that is versioned, well-maintained, and accessible in multiple languages. The portal will be based on the auto-generated OpenAPI definition, making sure that the documentation reflects any changes to the OpenAPI definition in real-time.

The official multi-language SDKs will be generated using tools like Swaggen and will be hosted on a dedicated GitHub repository. This will allow developers to easily explore the API documentation and use the SDKs to integrate with Bastionary in their projects.

## Consequences

By creating a public API documentation portal and official multi-language SDKs, we will:

* Improve developer experience by providing a centralized location for API documentation and easy code generation
* Increase adoption and usage of the Bastionary API by making it easier for developers to integrate with it
* Enhance the perception of Bastionary as a developer-friendly platform by providing a professional API experience

## Alternatives

* Not creating the documentation portal and SDKs, which would mean that only developers with knowledge of the internal API documentation will be able to use Bastionary effectively.
* Creating a single-language SDKs, which would limit access to the API documentation and make it harder for developers to integrate with Bastionary.
