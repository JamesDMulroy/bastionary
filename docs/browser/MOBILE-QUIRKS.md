# iOS Safari + Android WebView idiosyncrasies and workarounds

## iOS Safari

### iOS Safari Specific Bugs and Workarounds

* **Safari does not support local caching**
	+ Solution: Set `cache_enabled` to `false` in the Cordova build settings.
* **Safari 6+ does not support `content-`prefixed properties**
	+ Solution: Use the non-content-prefixed properties instead (e.g. `transform` instead of `-webkit-transform`)
* **Safari 8+ does not support `userDraggable` attribute**
	+ Solution: Remove the `userDraggable` attribute from your code.

### iOS WebView

* **iOS WebView does not support local file access**
	+ Solution: Use the `cordova plugin file` scheme to access local files.
* **iOS WebView does not support `window.open` in Cordova 5+**
	+ Solution: Use the `cordova-plugin-wkwebview` plugin instead.
* **iOS WebView does not support local caching**
	+ Solution: Set `cache_enabled` to `false` in the Cordova build settings.
* **iOS WebView does not support `localStorage` API**
	+ Solution: Use the `localStorageCordova` plugin instead.

### Android WebView

* **Android WebView does not support `userDraggable` attribute**
	+ Solution: Remove the `userDraggable` attribute from your code.
* **Android prophets does not support local file access**
	+ Solution: Use the `cordova plugin file` scheme to access local files.
* **Android WebView does not support `window.open`**
	+ Solution: Use the `window.location.href` property instead.
* **Android WebView does not support local caching**
	+ Solution: Set `cache_enabled` to `false` in the Cordova build settings.

### prophets

* **prophets does not support local caching**
	+ Solution: Set `cache_enabled` to `false` in the Cordova build settings.
* **prophets does not support `localStorage` API**
	+ Solution: Use the `localStorageCordova` plugin instead.

### Cordova 5+ and Android 4.3+

* **Cordova 5+ and Android 4.3+ do not support local caching**
	+ Solution: Set `cache_enabled` to `false` in the Cordova build settings.
