# Contrast fixture tests

Use the [WCAG relative luminance](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance)
ratio: convert sRGB to linear channels, take weighted luminance, then
divide the lighter luminance plus 0.05 by the darker luminance plus 0.05.

| Color pair | Ratio (rounded for display) | Fixture result |
| --- | ---: | --- |
| `#ffffff` / `#333333` (either order) | 12.63:1 | Pass |
| `#00bcd6` / `#ffffff` | 2.29:1 | Fail |
| `#cccccc` / `#ffffff` | 1.61:1 | Fail |

Decide pass/fail on the unrounded ratio. For WCAG AA, normal text uses
4.5:1 and large text 3:1; applicable non-text controls and graphics use
3:1 against adjacent colors. Test the actual paired colors, including
composited translucent colors when relevant. These fixture vectors
neither change nor certify the product palette.
