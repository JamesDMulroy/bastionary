# CONTRACT-TESTING.md

## Introduction

This document outlines the testing process for the App Bastionary project. This process is based on the principles of pact broker, consumer-driven contract testing.

## Testing Strategy

*   **Consumer Driven Contract Testing**: The testing process is driven by the consumer of the API. The consumer will create contracts that define the expected behavior of the API. The broker will store and validate these contracts.
*   **Pact Broker**: The Pact Broker is a central component that stores and verifies the contracts created by the consumer. It will verify if the consumer and provider match the contracts.
*   **Brokered Contract Testing**: The Pact Broker will run automated tests against the provider's API, using the consumer's contracts. This ensures that the provider's implementation matches the contracts created by the consumer.

## Workflow

1.  **Create Consumer Contracts**: The consumer will create contracts that define the expected behavior of the provider's API. These contracts will be written in a Pact format and stored in the Pact Broker.
2.  **Broker Contracts**: The consumer will send the contracts to the Pact Broker for storage and validation.
3.  **Provider Implementation**: The provider will implement the API as described in the contracts.
4.  **Brokered Test Run**: The Pact Broker will run automated tests against the provider's API, using the consumer's contracts.
5.  **Results**: If the provider's implementation matches the contracts, the test will pass. If there are discrepancies, the test will fail.

## Tools

*   **Pact**: The Pact library is used to create and verify contracts.
*   **Pact Broker**: The Pact Broker is a central component that stores and verifies contracts.
*   **JUnit**: JUnit is used to create test classes and assertions.

## Example

Here's an example of a consumer's contract for a simple `getUsers` method:

```pact
provider:
  getUsers:
    get:
      - path: /api/users
        query:
          username: string
        responses:
          200:
            body:
              - id: integer
                name: string

In this example, the consumer is expecting the `getUsers` method to return a list of users with `id` and `name` properties. If the provider's implementation does not match this contract, the test will fail.
