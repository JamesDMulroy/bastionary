# Replay Protection in Bastion

## Introduction

Bastion is a real-time communication platform that enables low-latency event-driven applications. One key feature of Bastion is its ability to detect and prevent replay attacks, which can compromise the integrity of the event stream. This document outlines the replay protection mechanisms in Bastion, including timestamp tolerance, signature freshness, and dedup-by-event-id strategy.

## Timestamp Tolerance

Timestamp tolerance is a mechanism that prevents replay attacks by ensuring that the client-side timestamp of an event is close enough to the server-side timestamp. The server-side timestamp is the timestamp when the event was initially received. The client-side timestamp is the timestamp when the event was originally sent. If the client-side timestamp is too far away from the server-side timestamp, the event is considered stale and is rejected by the server.

### Configuring Timestamp Tolerance

To configure timestamp tolerance, you need to specify the acceptable range of time between the client-side and server-side timestamps. This can be done by setting the `timestamp_tolerance` property in the `config` file.

### Example

```json
{
  "timestamp_tolerance": 1000, // 1 second
  "signature": {
    "algorithm": "ed25519",
    "key": "your-key-here"
  }
}

## Signature Freshness

Signature freshness is a mechanism that prevents replay attacks by ensuring that the client-side signature of an event is fresh. The client-side signature is generated using a private key, and the server-side signature is generated using the same private key. If the client-side signature is too far away from the server-side signature, the event is considered stale and is rejected by the server.

### Configuring Signature Freshness

To configure signature freshness, you need to specify the acceptable time between the client-side and server-side signatures. This can be done by setting the `signature_freshness` property in the `config` file.

### Example

```json
{
  "signature_freshness": 1000, // 1 second
  "timestamp_tolerance": 1000, // 1 second
  "signature": {
    "algorithm": "ed25519",
    "key": "your-key-here"
  }
}

## Dedup-by-Event-Id Strategy

Dedup-by-Event-Id strategy is a mechanism that prevents replay attacks by ensuring that each unique event ID is only accepted once. If an event with the same ID is received multiple times, it is considered a replay attack and is rejected by the server.

### Configuring Dedup-by-Event-Id Strategy

To configure dedup-by-Event-Id strategy, you need to specify the acceptable window for each event ID. This can be done by setting the `dedup_window` property in the `config` file.

### Example

```json
{
  "dedup_window": 30000, // 30 seconds
  "signature_freshness": 1000, // 1 second
  "timestamp_tolerance": 1000, // 1 second
  "signature": {
    "algorithm": "ed25519",
    "key": "your-key-here"
  }
}

### Configuring All Mechanisms

To configure all mechanisms, you need to set all properties in the `config` file. This can be done by setting the following properties:

* `timestamp_tolerance`: 1 second
* `signature_freshness`: 1 second
* `dedup_window`: 30 seconds
* `signature`: {
  "algorithm": "ed25519",
  "key": "your-key-here"
}

### Example

```json
{
  "timestamp_tolerance": 1000, // 1 second
  "signature_freshness": 1000, // 1 second
  "dedup_window": 30000, // 30 seconds
  "signature": {
    "algorithm": "ed25519",
    "key": "your-key-here"
  }
}
