**SERVICE-MESH-POLICY.md**
======================

# Service Mesh Policy

## Overview

This document outlines the Service Mesh policy for [app Bastionary].

### Mesh Choice

We will use the following mesh:

| Mesh | Description |
| --- | --- |
| [Istio](https://istio.io/) |  Istio is a service mesh that provides a platform for service discovery, traffic management, and security. |

### mTLS Enforcement

*   Enforce mTLS (mutual Transport Layer Security) for all microservices communication.
*   Use the following certificates:
    *   `ca.crt`: root certificate for the certificate authority.
    *   `server.crt`: service instance certificates.
    *   `client.crt`: client certificates for service instances.

### Traffic Policy

*   Implement traffic shaping to limit the amount of traffic that can be sent between services.
*   Use the following traffic policy:

    | Service A | Service B | Request/Response |
    | --- | --- | --- |
    | 10ms | 10ms | 100ms |

### Observability Layer

*   Use the following observability tools:
    *   Prometheus for monitoring.
    *   Grafana for dashboarding.

### Service Instance Configuration

*   Each service instance will need to be configured with the following:

    | Environment Variable | Value |
    | --- | --- |
    `MESH_CA_CERT`: path to the CA certificate.
    `MESH_SERVER_CERT`: path to the service instance certificate.
    `MESH_CLIENT_CERT`: path to the client certificate.
    `MESH_TLS_ENABLED`: boolean flag to enable mTLS.

### Example

Here's an example of the service instance configuration:

```yml
env:
  - name: MESH_CA_CERT
    value: /path/to/ca.crt
  - name: MESH_SERVER_CERT
    value: /path/to/server.crt
  - name: MESH_CLIENT_CERT
    value: /path/to/client.crt
  - name: MESH_TLS_ENABLED
    value: "true"

### Notes

*   This policy is subject to change based on the evolving needs of the organization.
*   The observability layer will need to be configured according to the specific needs of the organization.
