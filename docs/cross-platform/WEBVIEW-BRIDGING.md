**Webview Bridging**
================

### Webview Bridge Contract

The webview bridge contract is used to handle requests and responses between the client and the server.

#### RPC Schema

The RPC (Remote Procedure Call) schema defines the interface between the client and server. The schema consists of the following methods:

*   **`init()`:** Initiates the bridge connection.
*   **`request(method, data, id)`:** Sends a request to the server.
*   **`response(id, data)`:** Responds to a request with data.
*   **`error(id, error)`:** Responds to a request with an error.

#### Error Envelope

The error envelope is used to wrap errors received from the server. It consists of the following properties:

*   **`id`:** The ID of the request that generated the error.
*   **`error`:** The error message.

#### Version Negotiation

The version negotiation is used to handle versioning differences between the client and server. The negotiation is done using the following methods:

*   **`version()`:** Returns the version of the client.
*   **`upgrade()`:** Upgrades the client to the server's version.
*   **`downgrade()`:** Downgrades the server to the client's version.

### Native Bridge Contract

The native bridge contract is used to handle requests and responses between the native code and the webview.

#### RPC Schema

The RPC schema defines the interface between the native code and the webview. The schema consists of the following methods:

*   **`nativeInit()`:** Initiates the native bridge connection.
*   **`nativeRequest()`:** Sends a request to the webview.
*   **`nativeResponse()`:** Responds to a request with data.
*   **`nativeError()`:** Responds to a request with an error.

#### Error Envelope

The error envelope is used to wrap errors received from the webview. It consists of the following properties:

*   **`id`:** The ID of the request that generated the error.
*   **`error`:** The error message.

#### Version Negotiation

The version negotiation is used to handle versioning differences between the native code and the webview. The negotiation is done using the following methods:

*   **`nativeVersion()`:** Returns the version of the native code.
*   **`webviewVersion()`:** Returns the version of the webview.
*   **`upgrade()`:** Upgrades the native code to the webview's version.
*   **`downgrade()`:** Downgrades the webview to the native code's version.
