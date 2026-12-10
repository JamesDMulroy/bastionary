# 0004-deployment-target
# ADR for deploy target (Hetzner, AWS, Cloudflare, Tauri-installer)

## Title
Choosing a deploy target for the Bastionary project.

## Problem
The Bastionary project requires deploying its infrastructure to a target environment. We need to decide which target environment to use.

## Decision
We will deploy to a combination of Hetzner, AWS, Cloudflare, and Tauri-installer.

## Rationale
We choose this combination of targets for the following reasons:

* Hetzner: Provides low-cost, high-performance servers.
* AWS: Scalability and reliability, but also high cost.
* Cloudflare: A global CDN that also provides security and performance benefits.
* Tauri-installer: A local development environment, ideal for testing and development.

## Alternatives Considered

* Google Cloud Platform: Similar to AWS, but with different pricing and features.
* Heroku: A platform-as-a-service (PaaS) for deploying and managing applications.
* Digital Ocean: A managed platform-as-a-service (PaaS) for deploying and scaling applications.
* Linode: A cloud platform that provides scalable and secure infrastructure.

## Conclusion
The combination of Hetzner, AWS, Cloudflare, and Tauri-installer provides the best balance of cost, performance, scalability, and features for the Bastionary project.
