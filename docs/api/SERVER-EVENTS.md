# Server-Sent Events

## Overview

Server-sent events (SSE) are a simple, efficient and event-driven API that allows for unidirectional communication between the server and the client.

## Retry Header

The server will send a `Retry-After` header in the event response, which indicates the time the client should wait before retrying the request. The format is an HTTP date in the format `Wed, 21 Sep 2016 14:30:00 GMT`.

## Last-Event-ID

The client will send a `Last-Event-ID` header in the request, which indicates the ID of the last event the client has received. The server will return the last event ID it has seen in the `Last-Event-ID` header of the response.

## Reconnect Strategy

The server supports three types of reconnect strategies:

* `polling`: the server will send events periodically.
* `long poll`: the client will send a `Keep-Alive` header to keep the connection open for a longer period.
* `eventsource`: the client will send an `EventSource` header to keep the connection open until an event is received.

## Example

### Example Request

GET /events HTTP/1.1
Host: example.com
Last-Event-ID: 1234567890
User-Agent: Mozilla/5.0 (Windows NT 6.1; rv:45.0) Gecko/20100101 Firefox/45.0
Accept: application/x-www-form-urlencoded, text/plain

### Example Response

HTTP/1.1 200 OK
Connection: keep-alive
Keep-Alive: 300
Last-Event-ID: 23456789
Retry-After: Thu, 22 Sep 2016 14:00:00 GMT
Event: event1
Data: {"data": "Hello, World!"}

HTTP/1.1 200 OK
Connection: keep-alive
Keep-Alive: 300
Last-Event-ID: 23456789
Retry-After: Thu, 22 Sep 2016 14:05:00 GMT
Event: event2
Data: {"data": "Hello, World!"}

HTTP/1.1 200 OK
Connection: keep-alive
Keep-Alive: 300
Last-Event-ID: 3456789
Retry-After: Thu, 22 Sep 2016 14:10:00 GMT
Event: event3
Data: {"data": "Hello, World!"}

### Example Client Code

```javascript
var source = new EventSource(new URL('http://example.com/events'));

source.onmessage = function(event) {
  console.log(event.data);
};

source.onerror = function(event) {
  console.log('error', event);
  source.close();
};

### Example Server Code

```python
from flask import Flask, Response

app = Flask(__name__)

@app.route('/events', methods=['GET'])
def get_events():
    last_event_id = request.headers.get('Last-Event-ID', default=None)
    retry_after = datetime.datetime.utcnow() + datetime.timedelta(minutes=10)
    event_id = 123456789
    data = {"data": "Hello, World!"}

    if last_event_id:
        if int(last_event_id) < event_id:
            event_id = int(last_event_id) + 1

    headers = {
        'Content-Type': 'application/json',
        'Last-Event-ID': event_id,
        'Retry-After': retry_after.strftime('%a, %d %H:%M:%S %a %Y %p %Z'),
    }

    return Response(
        app.response_class.ResponseStreamWithStats(),
        status=200,
        mimetype="text/event-stream",
        headers=headers,
        body=stream_with_stats(stream_body(data))
    )

def stream_with_stats(stream_body):
    def stream_data(chunk, consumer):
        consumer.write(chunk)

    def stream_stats(stat):
        print('stats', stat)

    try:
        stream_body = stream_body(stream_data, stream_stats)
        yield from stream_body
    except Exception as e:
        stream_stats({'type': 'error', 'message': e})

Note: This is just a basic example to illustrate the concept of server-sent events. In a production environment, you would need to handle more complex scenarios, such as reconnections, errors, and multiple events.
