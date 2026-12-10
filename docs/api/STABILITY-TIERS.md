`# Stabilities Tier Definitions

## Stable
- A change is considered stable if it does not break any other changes that have not themselves been marked as unstable.

## Experimental
- A change is considered experimental if it is known to break other changes that have not themselves been marked as unstable.
- A change is considered experimental if it is known to break no other changes, but may itself be broken by other changes.
- Experimental changes are subject to change at any time and may be removed or modified without warning.

## Breaking-Change Rules Per Tier
### Stable
- No change is allowed to break any other change that is marked as stable.
- If a breaking change is made, it must be marked as unstable and the breaking change must be reverted.

### Experimental
- A change is allowed to break any other change that is marked as experimental.
- Changes are not allowed to break changes that are marked as stable.
- Changes are allowed to break other experimental changes.
 
## Signaling
- The stable tier is the default tier unless otherwise specified.
- All new changes are initially considered stable.
- A change can be marked as experimental by the maintainer of the change.
- A change can be marked as unstable by the maintainer of the change if it breaks other changes.
- The maintainer of a change may choose to mark a change as stable after it has been marked as unstable for a certain period of time and has not broken other changes during that time. 
- A change can be removed from the experimental tier and marked as stable if it no longer breaks other changes.
- Changes that are no longer breaking other changes and are no longer experimental can be marked as stable.
