# Legacy Browser and IE 11 Handling
===========================

This project requires support for legacy browsers. Here are some considerations and recommendations for how to handle this.

## Introduction

Internet Explorer 11 (IE11) was the last version of Microsoft's Internet Explorer browser.
It was released in 2014 and was eventually replaced by Edge.
This is why we need to be prepared to handle this browser for the foreseeable future.

### Supported Browsers

Our app will support the following browsers:

*   IE 11
*   IE 8 and 9 (via polyfills and other hacks, but we'll try to avoid this)

### Polyfills and Polyfill Choices

We'll use polyfills for the following features that are not supported by IE 11:

*   Flexbox (use [flexible](https://github.com/klindert/flexible) polyfill)
*   Flexbox (use [css-grid](https://github.com/bvaughan/css-grid-polyfill) polyfill)

### Polyfills for other unsupported features

We'll use [modernizr](https://github.com/paulirish/detectie) to detect and fix other unsupported features.

### Handling Unsupported Browsers

For other browsers than IE11, we'll do the following:

*   If the browser is not IE 11, we'll use the latest polyfills available for the specific browser
*   If the browser is older than IE 11, we'll use polyfills for the specific features not supported by that browser

### Graceful Degradation

We'll try to make our app degrade gracefully, but this will be done at the cost of features, and not at the cost of usability.

### Conclusion

We'll do our best to make our app work on as many browsers as possible, but this is a legacy project, so we need to be realistic about what can be done.

### Polyfills for other unsupported features

We'll add polyfills for other features that are not supported by IE11 as needed.

### Example usage

We'll use the following polyfills:

*   [flexible](https://github.com/klindert/flexible) polyfill for `display: flex` and friends

### References

Here's a reference to [MDN](https://developer.mozilla.org/en-US/) for more information about supported features in different browsers.

### Polyfills for other unsupported features

We'll add polyfills for other features as needed.
