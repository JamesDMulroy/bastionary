# Event-Canon: FANOUT-TIERS

## Overview

This document outlines the different webhook tiers and their associated rate limits, as well as the signing differences for internal, partner, and customer webhooks.

## Tiers

### Tier 1: Internal

* **Event Queue Size:** 1000 events
* **Event Queue TTL:** 30 days
* **Rate Limit:** 100 events per minute
* **Signing:**
	+ Signature Type: HMAC-SHA256
	+ Key Type: Secret key (shared with internal users)
* **Use Cases:** Internal webhooks for development and testing purposes

### Tier 2: Partner

* **Event Queue Size:** 100,000 events
* **Event Queue TTL:** 14 days
* **Rate Limit:** 500 events per minute
* **Signing:**
	+ Signature Type: HmacSHA256
	+ Key Type: API key (shared with partner users)
* **Use Cases:** Partner webhooks for integration with partner platforms

### Tier 3: Customer

* **Event Queue Size:** 1,000,000 events
* **Event Queue TTL:** 30 days
* **Rate Limit:** 2000 events per minute
* **Signing:**
	+ Signature Type: HmacSHA256
	+ Key Type: Access token (shared with customer users)
* **Use Cases:** Customer webhooks for production use cases

## Signing Differences

* **Internal vs Partner:** Internal users use a secret key for signing, while partner users use an API key.
* **Partner vs Customer:** Partner users use an API key for signing, while customer users use an access token.

## Rate Limits

* **Tier 1:** 100 events per minute
* **Tier 2:** 500 events per minute
* **Tier 3:** 2000 events per minute

## Signing Key Rotation

* We rotate signing keys for internal users every 30 days.
* We rotate signing keys for partner users every 90 days.
* We rotate signing keys for customer users every 180 days.
