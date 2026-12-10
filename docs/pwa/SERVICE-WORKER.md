**SERVICE-WORKER.md**
================

**Overview**
-----------

Bastionary Service Worker is a service worker implementation for PWA apps built with React and React Native.

**Versioning**
------------

*   Latest version: `1.0`
*   Version control: [GitHub](https://github.com/your-bastionary-repo)

**Update Flow**
-------------

To update the service worker, follow these steps:

1.  Open the terminal in your project directory.
2.  Run `npm install` to install any dependencies.
3.  Run `npm install @your-bastionary-name/service-worker` to install the updated service worker package.
4.  Update the `manifest.json` file with the new version number.
5.  Run `npm run update` to update the service worker.

**Skip Waiting Policy**
-------------------

If you are using the skip waiting policy, you can enable it by setting the `skipWaiting` option to `true` in the `manifest.json` file.

**Kill SW Path**
----------------

To kill the service worker, navigate to `chrome://net-internals` in the Chrome browser, find the service worker's ID, and click on the "Kill" option.

### Code

```javascript
// Update manifest.json file

{
  "name": "your-app-name",
  "version": "new-version-number",
  "short_name": "your-app-short-name",
  "icons": [
    ...
  ],
  "service_worker": {
    "url": "/your-service-worker-url",
    "skipWaiting": true // enable skip waiting policy
  }
}

// In the service worker code
// Update the code in the service worker script to handle the new features or bug fixes

// Example of how to handle update flow
self.addEventListener('update', function(event) {
  // Handle update event
  console.log('Update event received');
  // Update code here
  // ...
});

// Example of how to handle skip waiting policy
if (this.skipWaiting) {
  console.log('Skip waiting policy enabled');
  // Code to handle skip waiting policy
  // ...
}

Note: This is just an example and you should update the code according to your app's requirements.
