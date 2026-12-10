**Pulumi provider ADR**
======================

**Status:**
Proposed

**Context:**
Bastionary is a Python package for building serverless applications. Currently, it uses AWS Lambda as its provider. However, we are exploring alternative options to diversify our provider support and improve flexibility.

**Decision:**
We will not implement a Pulumi provider for the 0.1 release. This decision is based on:

* Limited resources available for implementation and testing
* Lack of clear use cases and requirements for a Pulumi provider
* Prioritization of core features and functionality

**Consequences:**
Not implementing a Pulumi provider will:

* Delay Pulumi support for Bastionary
* Impact adoption and adoption rate
* Potentially lead to feature parity issues with competitors

**Alternatives:**
We can consider alternative approaches, such as:

* Focusing on developing a Pulumi plugin rather than a provider
* Partnering with other maintainers or contributors to accelerate development
* Re-evaluating the decision if new use cases or requirements emerge.
