# FEATURE-DETECTION

## Feature Detection

This feature detects and returns the best possible browser features and polyfills that are supported.

### Polyfills

This feature provides a list of polyfills that can be used to support older browsers.

### Polyfills List

The following polyfills are available for detection:

* `cssFloat`: Polyfill for `cssFloat` property
* `CSS.supports`: Polyfill for `supports` property
* `CSS.supports`: Polyfill for `style` property
* `Element.prototype.matches`: Polyfill for `matches` method
* `document.querySelector`: Polyfill for `querySelector` method

### Feature Detection

This feature provides a way to detect the best possible browser features and polyfills.

### Detection Options

The following detection options are available:

* `all`: Return all possible features and polyfills.
* `none`: Return no features and polyfills.
* `cssFloat`: Return only the `cssFloat` polyfill.
* `CSS.supports`: Return only the `CSS.supports` polyfill.

### Examples

```javascript
// Get all features and polyfills
return FEATURE_DETECTION.all();

// Get only the cssFloat polyfill
return FEATURE_DETECTION.cssFloat();

// Get only the CSS.supports polyfill
return FEATURE_DETECTION.CSS.supports();

### Polyfill Loading

Polyfills are loaded based on the detection results.

### Fallback Decisions

If a polyfill is not available, a fallback is used. Fallbacks are also loaded based on theประก
