# Product statistics example

The [product statistics service](../../app/services/product_stats.py)
exposes `get_product_stats(db, slug)`. In an isolated fixture, create an
inert product and associated activity, then read the result:

```python
summary = await get_product_stats(fixture_db, "sample-product")
print(summary["product_slug"], summary["active_licenses"], summary["total_downloads"])
```

The fixture's aggregate estimates are not a payment ledger or proof of
settlement. Never use production product records for this example.
