# Product catalog glossary

- **Product:** A catalog record defined by the [product model](../app/models/product.py).
- **Slug:** The product's unique catalog identifier, distinct from display text.
- **Release:** A versioned build represented by an [app version record](../app/models/app_version.py).
  A source record does not by itself establish that a release was published.
- **Filter:** A condition narrowing the records shown. No matches does
  not mean the unfiltered catalog is empty.
- **Unavailable:** The app could not determine a result. Do not render
  this as a known zero.

Planning labels are not shipped product surfaces unless the corresponding
source and acceptance evidence establish it.
