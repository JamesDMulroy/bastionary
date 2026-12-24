# Day 2: follow a catalog result

1. Start with the [architecture overview](../architecture-overview.md).
2. Read [the product service](../../app/services/product.py). Trace the
   filters, stable ordering and returned total from the product list.
3. Locate relevant fixtures in [tests](../../tests). In a disposable
   checkout, use synthetic records to compare a populated page, an empty
   page and a page with timestamp ties. Record the source revision,
   fixture and observed result. Do not reuse live data or start shared services.
4. Keep the patch focused and document current behavior and any untested
   integration separately.
