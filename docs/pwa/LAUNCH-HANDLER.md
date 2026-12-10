# LAUNCH HANDLER
================

## Overview
-----------

The Launch Handler is a component that manages the lifecycle of PWA apps.

### Behavior
------------

The Launch Handler is responsible for managing the lifecycle of PWA apps, including:

*   **Focus Existing vs New Instance**
    *   When an app is already running, the Launch Handler will bring the existing instance to the foreground.
    *   When a new instance is launched, the Launch Handler will create a new instance of the app.

### Scope
------------

The Launch Handler is designed to work with the following scope:

*   **Web App**: The Launch Handler will work with web apps that have a manifest file.
*   **Local Files**: The Launch Handler will work with local files that have a manifest file.
*   **Remote Files**: The Launch Handler will work with remote files that have a manifest file.

### Example Use Cases
--------------------

*   **Existing App Instance**: If an app is already running, and the user clicks on the app icon again, the Launch Handler will bring the existing instance to the foreground.
*   **New App Instance**: If an app is not running, and the user clicks on the app icon, the Launch Handler will create a new instance of the app.

### Code
------

The Launch Handler can be implemented using the following code:

```javascript
const LaunchHandler = {
  // ...
}

### API
------

The Launch Handler exposes the following API:

*   `handleLaunch(appId)`
	+ Handles the launch of an app.
	+ If an app is already running, it will bring the existing instance to the foreground.
	+ If an app is not running, it will create a new instance of the app.
*   `isAppRunning(appId)`
	+ Checks if an app is already running.
*   `getExistingAppInstance(appId)`
	+ Returns the existing instance of an app.

### Notes
------

The Launch Handler is designed to be extensible and can be customized to meet specific requirements.

### Commit Messages
----------------

When committing changes to the Launch Handler, please follow the following commit message format:

*   `feat: Add new feature for focus existing vs new instance behavior`
*   `fix: Fix bug with scope`

### API Documentation
-------------------

The Launch Handler exposes the following API documentation:

*   `handleLaunch(appId)` [description]
	+ [description]
*   `isAppRunning(appId)` [description]
	+ [description]
*   `getExistingAppInstance(appId)` [description]
	+ [description]
