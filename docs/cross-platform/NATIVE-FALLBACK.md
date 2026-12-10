# Native Fallback for Cross-Platform Features

When running your application on multiple platforms, it's possible that a feature may not be available on all platforms. For example, a feature that requires a specific API or hardware capability may not be available on all platforms. In this case, you can use a native fallback to provide a fallback implementation that works on all platforms.

## Fallback Path

To implement a native fallback, you can create a fallback path that is executed when the required feature is not available. This path should be designed to be as close as possible to the original feature, and should be used to provide a good user experience even when the feature is not available.

## Example

For example, if you have a feature that requires the `getUserMedia` API, which is not available on the web, you can use the native fallback path to provide a local media stream fallback on other platforms.

### Code

```javascript
// Check if the getUserMedia API is available
if (window.getUserMedia) {
  // Execute the original feature implementation
  const stream = window.getUserMedia();
  // ...
} else {
  // Execute the native fallback implementation
  navigator.mediaDevices.getUserMedia({ video: true, audio: false })
    .then(stream => {
      // Use the native fallback stream
      // ...
    });
}

### Fallback Features

Here are some examples of features that may require a native fallback on different platforms:

* `getUserMedia`: not available on web, fallback to `navigator.mediaDevices.getUserMedia`
* `requestAnimationFrame`: not available on some older browsers, fallback to `setTimeout`
* `File API`: not available on Safari, fallback to `navigator.files` property

Note that the native fallback should be as close as possible to the original feature, and should provide a good user experience even when the original feature is not available.

## Example Platforms

Here are some examples of platforms where a native fallback may be required:

* Web
* Android
* iOS
* Firefox OS

Note that the specific fallbacks and their implementation will depend on the specific platform and feature, and should be tested and verified on each platform.
