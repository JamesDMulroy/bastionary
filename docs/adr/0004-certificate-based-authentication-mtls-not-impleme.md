**Certificate-based authentication (mTLS)**
==============================

**Status:** Proposed

**Context**
----------

* Bastionary is a secure, decentralized, and scalable authentication system.
* mTLS is a modern, mutual TLS-based authentication protocol that provides end-to-end encryption and authentication.
* mTLS is designed to provide a more secure and efficient alternative to traditional client-certificate authentication.

**Decision**
----------

We will not implement certificate-based authentication (mTLS) in Bastionary at this time.

**Consequences**
-------------

* Not implementing mTLS means we will not be able to take advantage of the security and performance benefits it provides.
* We will need to continue using traditional client-certificate authentication, which may not be as secure or efficient.
* Our system will not be able to integrate with existing mTLS implementations, potentially limiting its compatibility and usefulness.

**Alternatives**
-------------

* We may consider implementing other authentication protocols, such as OAuth or OpenID, which offer similar benefits to mTLS.
* We will continue to evaluate mTLS and reassess its implementation in the future, if there are changes in the ecosystem or if our priorities shift.
* We will focus on implementing other features and improving existing ones to address current user needs.
