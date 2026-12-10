# GraphQL Rate Limiting
====================================

Bastionary supports several mechanisms for limiting the rate at which clients can query the server. This helps to prevent abuse and ensure that resources are not overutilized.

### Query Cost Analysis

Before enabling rate limiting, you need to understand how queries are analyzed for cost. We use the following algorithm:

1. **Number of fields**: Each field selected in the query contributes to the query cost. We charge 1 point per field.
2. **Selection depth**: If a field has a subfield selection, we charge extra points for each level of depth. For example, `query { user { name, address { city, state } } }` would be 3 points (1 for `user`, 1 for `address`, 1 for `address.city`, and 1 for `address.state`).
3. **Selection breadth**: We also charge extra points for the number of fields selected. For example, `query { user { name, address { city, state, zip } } }` would be 2 points for `user` and 3 points for `address`.

### Rate Limiting Options

Bastionary supports two types of rate limiting: **time-based** and **query-based**.

#### Time-Based Rate Limiting

This type of rate limiting is based on the time interval between queries. You can specify a time window (in seconds) to enforce a maximum number of queries within that window.

*   **Window**: Time window in seconds.
*   **Max Queries**: Maximum number of queries within the window.
*   **Refetch Interval**: Time in seconds before the window starts refetching.

#### Query-Based Rate Limiting

This type of rate limiting is based on the query cost. You can specify the maximum query cost per window.

*   **Cost Window**: Window size in terms of cost points.
*   **Max Cost**: Maximum cost within the window.
*   **Refetch Interval**: Time in seconds before the window starts refetching.

### Allowing Listed Queries

Bastionary provides an **allowlisted** field that allows you to specify queries that are exempt from rate limiting. This can be useful for APIs that have high-priority queries.

### Configuration

You can configure rate limiting in the `bastionary.config.json` file.

```json
{
  "rateLimiting": {
    "timeBased": {
      "enabled": true,
      "window": 60, // 1 minute
      "maxQueries": 5,
      "refetchInterval": 60 // 1 minute
    },
    "queryBased": {
      "enabled": true,
      "costWindow": 100,
      "maxCost": 50
    },
    "allowlistedQueries": {
      "myHighPriorityAPI": "*"
    }
  }
}

### Example

To allow the `myHighPriorityAPI` API to bypass rate limiting, you would add a field to the API's schema definition:

```bash
# In schema.graphql
type Query {
  helloWorld: String!
  # ...
  allowlistedQueries: [Query!]! @bastionary(allowlisted: "myHighPriorityAPI")
}

# In bastionary.config.json
"allowlistedQueries": {
  "myHighPriorityAPI": "*"
}

In this example, the `helloWorld` field would be subject to rate limiting, while the `allowlistedQueries` field would not. The `myHighPriorityAPI` API would be allowed to bypass rate limiting.
