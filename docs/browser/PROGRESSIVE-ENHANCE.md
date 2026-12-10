# Progressive Enhancements

Progressive enhancements are incremental improvements or updates to the base experience, initially available by default, and only later layered on top of the base experience once the enhanced versions are supported.

## Initial Experience

The base experience should be functional and usable for all users, even if it's not the most optimal or modern version of the experience.

## Enhanced Experience

When supported, the enhanced experience should be available and clearly distinguishable from the base experience, allowing users to choose between the two options.

## Layered Loading

New enhancements should be layered on top of the base experience in a way that doesn't break or disrupt the base experience, and doesn't require users to relearn or adjust to new patterns or behaviors.

### Example

* **Base Experience**: A basic button that works for all users.
* **Enhanced Experience**: A button with a hover effect, only available on supported browsers that support CSS transitions.
* **Layered Loading**: On supported browsers that support CSS transitions, the enhanced button loads with the hover effect first, and then the basic button loads as a fallback.
