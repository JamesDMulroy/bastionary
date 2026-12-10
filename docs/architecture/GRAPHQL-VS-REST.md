**Graphql-REST Hybrid Patterns**
===========================

**Overview**
-----------

Bastionary's GraphQL-REST hybrid pattern is a compromise between traditional REST and GraphQL APIs. This approach uses GraphQL as the primary query language, but still employs RESTful principles and endpoints for data access.

**Why GraphQL-REST Hybrid**
-------------------------

While GraphQL is excellent for complex, real-time querying and mutations, traditional REST APIs are often more straightforward for simple data access. This hybrid approach allows us to leverage the benefits of both worlds.

### Patterns

### 1. **Query**

*Use the GraphQL schema to define the query**

```yaml
type Query {
  helloWorld: String
}

```javascript
// Define a GraphQL query for /api/hello-world
const query = `
  query {
    helloWorld
  }
`;

### 2. **Endpoint**

*Create a standard REST endpoint for the query**

```bash
# API Gateway
const express = require('express');
const graphqlHTTP = require('express-graphql');

const schema = new GraphQLSchema();

const app = express();
app.use('/api', graphqlHTTP({ schema, graphiql: true }));

###ประก 3. **Resolver**

*Implement the resolver for the query**

```javascript
const { helloWorld } = 'Hello, World!';

### 4. **Client**

*Use the GraphQL client to fetch the data**

```javascript
const client = new GraphQLClient();

client.query({ query: `
  query {
    helloWorld
  }
` });

### 5. **Response**

*Returnประก the response from the server**

```javascript
{
  "data": {
    "helloWorld": "Hello, World!"
  },
  "extensions": {
    "message": "GraphQL query executed successfully"
  }
}

**Rationale**
------------

*   **Decoupling**: The GraphQL client and server are loosely coupled, allowing for easier testing, debugging, and maintenance.
*   **Scalability**: The GraphQL server can be easily scaled independently of the GraphQL client.
*   **Flexibility**: This hybrid approach allows for a flexible and efficient API that can adapt to changing requirements.

### Example Use Cases

*   **Simple data access**: Use the GraphQL-REST hybrid pattern for simple data access where the data is relatively static.
*   **API gateway**: Use the GraphQL-REST hybrid pattern as a gateway for microservices, allowing for a uniform API surface.
*   **Microservices**: Use the GraphQL-REST hybrid pattern to communicate between services where data is complex and requiresประก GraphQL queries.

**Benefits**
------------

*   **Simplified client-side logic**: Clients only need to know GraphQL, making it easier to develop and maintain.
*   **Improved server-side logic**: The server can easily adapt to changing requirements without affecting the client.
*   **Faster development**: Development speed increases as the focus is on the GraphQL API, making it easier to build and maintain.
