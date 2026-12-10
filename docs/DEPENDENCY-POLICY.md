# DEPENDENCY POLICY
================

**Overview**

Bastion is a software tool that depends on various open-source libraries and frameworks.
This document outlines our dependency policy, including accepted licenses, security considerations, and guidelines for updating dependencies.

**Accepted Licenses**

We only accept dependencies with licenses that are compatible with the MIT License. This includes:

* MIT License
* Apache License 2.0
* BSD License
* GPL License (version 3 or later)
* LGPL License (version 2.1 or later)

**Security Considerations**

We prioritize security and only accept dependencies with a clean security track record. We use the following guidelines to evaluate dependencies:

* No dependencies with a CVE (Common Vulnerabilities and Exposures) of High or Critical severity.
* No dependencies with a CVE of Medium severity unless they are fixed or patched in a timely manner.
* No dependencies with a history of security vulnerabilities.

**Version Pinning Policy**

We pin dependencies to specific versions or version ranges to ensure consistent behavior and prevent unexpected changes. We use the following version pinning policy:

* We pin dependencies to the latest version of the major release (e.g., 1.x, 2.x, etc.).
* We avoid using `^` or `~` to pin dependencies, unless it's a minor bug fix.
* We use `~` to pin dependencies if there's a minor release (e.g., 1.9.1, 2.1.2, etc.).

**Vendoring Rules**

We vendor (fork and re-release as a separate package) dependencies that are:

* Critical to the project's functionality.
* Not easily maintained or updated.
* Have a significant impact on project stability or performance.

**Supply-Chain Audit Cadence**

We audit our dependencies regularly to ensure they meet our security and version pinning policies. We use the following cadence:

* We audit dependencies every 1-2 weeks.
* We update dependencies as soon as possible after a security vulnerability is discovered.
* We review and update our dependency policies every 6-12 months.

**References**

* [OWASP Security Best Practices](https://www.owasp.org/index.php/Security_Checklist)
* [OWASP Dependency Vulnerabilities](https://www.owasp.org/index.php/OWASP_Dependency_Vulnerabilities)

Note: This policy is subject to change as our project and ecosystem evolve.
