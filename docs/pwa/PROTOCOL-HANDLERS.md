# Protocol Handlers

## Overview

Protocol handlers are a core component of the app Bâtisserie (formerly known as PWA).

## Use Cases

*   Handle URLs that require authentication and authorization
*   Handle URLs that require specific HTTP headers to be set
*   Handle URLs that require special encoding or decoding
*   Handle URLs that need to be proxied or proxified
*   Handle URLs that require specific content type to be set
*   Handle URLs that need to be redirected

## Implementation

To implement a protocol handler, you'll need to create a JavaScript file in the `docs/pwa/protocol-handlers` directory.

### Example

Here's an example of a simple protocol handler for the `web+app://` scheme:

// docs/pwa/protocol-handlers/web-app.js

const { scheme } = require('url');

module.exports = {
  scheme: 'web+app://',
  handleRequest(url, callback) {
    // Do something with the URL
    // You can call the callback function to pass the result back to the app
  },
};

### Using the Protocol Handler

Once implemented, you can use the protocol handler in your app's `config.xml` file like this:

```xml
// config.xml

<manifest xmlns="http://www.w3.org/2006/07/06/package">
    <app>
        <name>My App</name>
        <description>My App</description>
        <icon src="icon.png"/>
        <start-file src="index.html"/>

        <protocol-handlers>
            <protocol-handler href="web+app://"/>
        </protocol-handlers>
    </app>
</manifest>

This will tell the browser to use the `web+app://` protocol handler for all URLs that start with `web+app://`.
