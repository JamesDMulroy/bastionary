`# K8S-DEPLOYMENT-STRATEGY
# Introduction
This document outlines the strategy for deploying and managing applications on Kubernetes (K8S) cluster.

## Namespace per Environment
*   Each environment (dev, staging, prod) has its own namespace (e.g., `dev`, `stg`, `prod`).

## HPA (Horizontal Pod Autoscaling) and VPA (Vertical Pod Autoscaling) Tuning
*   HPA: enabled on all namespaces.
*   VPA: enabled on all namespaces.
*   HPA/VPA scaling: 80/20 (80% of the maximum capacity, 20% of the remaining resources for buffer).

## PDB (Pod Disruption Budget) Configuration
*   PDB: enabled on all namespaces.
*   PDB value: 10% (i.e., 10% of the total number of pods can be terminated concurrently).

## Network Policies
*   Network policies:
    *   Network policy for `default` namespace: `allow-all`.
    *   Network policy for other namespaces: `none` (i.e., all network traffic is restricted).

## Deployment Artifacts
*   Deployment artifacts are stored in the following locations:
    *   `deployments`: `artifacts/deployments/`.
    *   `persistent-volumes`: `artifacts/persistent-volumes/`.

## Miscellaneous
*   K8S cluster: 3 node cluster with 3 zones (1 zone per node).
*   CNI (Container Network Interface): Calico network provider.`
