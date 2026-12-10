**ACTIVITY-FEED.md**

# Activity Feed Schema

## Schema Definition

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "description": "Unique identifier for the activity"
    },
    "user_id": {
      "type": "integer",
      "description": "ID of the user who created the activity"
    },
    "timestamp": {
      "type": "string",
      "format": "date-time",
      "description": "Timestamp when the activity was created"
    },
    "title": {
      "type": "string",
      "description": "Title of the activity"
    },
    "description": {
      "type": "string",
      "description": "Description of the activity"
    },
    "type": {
      "type": "string",
      "enum": ["post", "comment", "like", "share"],
      "description": "Type of activity (post, comment, like, share)"
    },
    "data": {
      "type": "object",
      "description": "Additional data related to the activity"
    }
  }
}

## Ordering and Filtering

The activity feed can be ordered by the following fields:

* `timestamp`: Newest first
* `type`: Type of activity (e.g., posts first, then comments)
* `user_id`: User's ID (e.g., show activities from a specific user)

## Permission Scoping

The activity feed can be filtered by the following scopes:

* `public`: Show all activities
* `user`: Show activities from the authenticated user
* `group`: Show activities from the authenticated user's group

## Real-Time Push

The activity feed can be pushed to the client in real-time using WebSockets. The client can subscribe to a specific channel to receive new activities as they are created.

### Example

To subscribe to the activity feed, the client can send the following message to the server:
```json
{
  "type": "subscribe",
  "channel": "activity-feed",
  "user_id": 123
}
The server will then push new activities to the client in real-time as they are created.

Note: The exact implementation details for the real-time push will depend on the specific technology stack being used.
