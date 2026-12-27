"""Payment providers for seller checkouts. Importing this package registers them."""
from payments import coinbase, lemonsqueezy, paddle, paypal, stripe  # noqa: F401  (registers the adapters)
