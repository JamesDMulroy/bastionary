# Outbound event names

These are the registered names in the [event service](../app/services/webhooks_outbound.py).
Registration describes what can be selected. It does not prove that each
event has a producer, is enabled on a particular instance or has ever been delivered.

- `login`
- `mfa-pass`
- `mfa-fail`
- `role-change`
- `audit-event`

For design discussion only, an event can be represented schematically as
a registered name and an illustrative record reference such as
`example-001`. This is not a payload schema or a delivery receipt.
