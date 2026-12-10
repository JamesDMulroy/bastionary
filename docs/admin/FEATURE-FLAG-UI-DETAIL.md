# Feature Flag UI Detail

This feature flag is used to toggle the visibility of a specific feature in the UI.
### Flag List Table

| Flag | Description |
| --- | --- |
| `Bastionary` | Toggle the visibility of Bastionary |

### Environment Variables

| Variable | Default Value | Description |
| --- | --- | --- |
| `Bastionary_ENABLED` | `true` | Toggle the visibility of Bastionary |

### Slider UI

| Slider Label | Description |
| --- | --- |
| `Bastionary Feature` | Toggle the visibility of Bastionary |
| Min Value | 0 |
| Max Value | 100 |
| Step | 1 |

### History

| Version | Description |
| --- | --- |
| 1.0 | Initial implementation |
| 1.1 | Added support for toggle UI |
| 1.2 | Added support for % rollout slider |
