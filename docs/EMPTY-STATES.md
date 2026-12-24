# Catalog and release empty states

These are contributor copy patterns, not a claim that deployed pages
already use them.

| Condition | Suggested copy and next step |
| --- | --- |
| Catalog returned no records | “No products yet.” Show an available way back to the catalog overview. |
| Filter returned no matches | “No products match these filters.” Offer to clear the filter. |
| Product has no release | “No release is available for this product.” Do not show a working download affordance. |
| Data unavailable | “Couldn’t load products.” Offer retry; do not show an empty count. |

Expose the state as text, keep actions keyboard reachable, and announce
meaningful result changes without forcing focus. A loading state is
distinct from these four outcomes.
