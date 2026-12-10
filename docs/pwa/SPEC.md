# SPEC.md

**PWA Spec**

## Manifest Fields

*   **name**: Required. The name of the web app.
*   **short_name**: Optional. The short name of the web app.
*   **shortcuts**: Optional. A list of shortcuts to display in the launcher.
*   **start_url**: Optional. The URL to display in the browser's top-level navigation when the app is not in the foreground.
*   **lang**: Optional. The language of the web app.
*   **description**: Optional. A description of the web app.
*   **icons**: Optional. A list of icons to display in the launcher.
*   **background_color**: Optional. The background color of the web app.
*   **display**: Optional. The orientation and display settings for the web app.
*   **lang**: Optional. The language of the web app.
*   **theme_color**: Optional. The theme color of the web app.
*   **dir**: Optional. The direction of the web app.
*   **name**: Optional. The name of the web app.
*   **short_name**: Optional. The short name of the web app.
*   **description**: Optional. A description of the web app.
*   **lang**: Optional. The language of the web app.
*   **display**: Optional. The orientation and display settings for the web app.
*   **background_color**: Optional. The background color of the web app.
*   **icons**: Optional. A list of icons to display in the launcher.
*   **scope**: Required. The scope of the web app.
*   **start_url**: Optional. The URL to display in the browser's top-level navigation when the app is not in the foreground.
*   **service_workers**: Optional. A list of service workers.
*   **display**: Optional. The orientation and display settings for the web app.

### Service Worker

*   **scope**: Required. The scope of the service worker.
*   **script**: Required. The script of the service worker.

### Push Permission Flow

*   **service_worker**: Required. The service worker for the push permission.
*   **scope**: Required. The scope of the push permission.
*   **permission**: Required. The push permission.
*   **push_scope**: Required. The scope of the push permission.
*   **push**: Required. The push message.

### Push Permission

*   **service_worker**: Required. The service worker for the push permission.
*   **scope**: Required. The scope of the push permission.
*   **permission**: Required. The push permission.
*   **push_scope**: Required. The scope of the push permission.
*   **push**: Required. The push message.
