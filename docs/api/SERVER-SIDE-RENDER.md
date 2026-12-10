**Server-Side Rendering**
================

Bastionary uses the following strategies for server-side rendering:

### 1. **Static HTML Generation**

Bastionary can generate static HTML for pages and components on the server. This is useful for:

*   **SEO**: Search engines can crawl and index the static HTML, improving search engine rankings.
*   **Performance**: Static HTML is faster to load than dynamically generated content.
*   **Content security**: Static HTML is less susceptible to security issues, as it's less likely to be compromised by user input.

#### Example

```bash
GET /example/page HTTP/1.1

The server generates the static HTML for the `/example/page` page and returns it as the response.

### 2. **Streaming Responses**

Bastionary uses streaming responses to send the rendered component or page as a response to the client. This is useful for:

*   **Real-time updates**: Streaming responses enable real-time updates to the client without requiring a full page reload.
*   **Progressive rendering**: Streaming responses allow the client to start rendering the page before the entire response is received.

#### Example

```bash
GET /example/page/stream HTTP/1.1
Accept: text/html

HTTP/1.1 200 OK
Content-Type: text/html

<stream>
<!-- HTML content -->
</stream>

### 3. **Hydration prophets**

Bastionary uses hydration prophets to hydrate components or pages with data from the server. This is useful for:

*   **Data binding**: Hydration prophets enable data binding between the server and the client.
*   **Server-side data processing**: Hydration prophets allow the server to process data before sending it to the client.

#### Example

```bash
GET /example/data HTTP/1.1
Accept: application/json

HTTP/1.1 200 OK
Content-Type: application/json

{
  "data": {
    "name": "John Doe",
    "email": "johndoe@example.com"
  }
}

### 4. **Streaming data**

Bastionary uses streaming data to send data from the server to the client in chunks. This is useful for:

ประก

```bash
GET /example/data/stream HTTP/1.1
Accept: application/json

HTTP/1.1 200 OK
Content-Type: application/json

<stream>
{
  "data": {
    "name": "John Doe"
  }
}
<EOF>

<stream>
{
  "data": {
    "email": "johndoe@example.com"
  }
}
<EOF>

Note: The above examples are for illustration purposes only and may not reflect the exact implementation of the server-side rendering strategies in Bastionary.
