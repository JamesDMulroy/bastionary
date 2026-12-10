#!/usr/bin/env # -*- coding: utf-8 -*-
import pytest

def test_happy_path():
    # Create a new test context (e.g. for a new user)
    ctx = 'new_user'
    # Create a new channel ID
    channel_id = 'my_channel'
    
    # Publish on the channel
    from app.routers.sse import channel_pub_endpoint
    pub_data = channel_pub_endpoint.publish(ctx, channel_id, {'test_data': 'Hello, World!'})
    
    # Subscribe to the channel
    from app.routers.sse import channel_sub_endpoint
    sub_data = channel_sub_endpoint.subscribe(ctx, channel_id)
    
    # Check that the subscription works as expected
    assert sub_data == {'channel_id': channel_id}
    
    # Unsubscribe and check that no message is received
    from app.routers.sse import channel_unsub_endpoint
    channel_unsub_endpoint.unsubscribe(ctx, channel_id)
    pub_data = channel_pub_endpoint.publish(ctx, channel_id, {'test_data': 'Hello, World!'})
    assert pub_data is None
    
    def test_failure_path():
        # Attempt to subscribe without publishing first
        from app.routers.sse import channel_sub_endpoint
        sub_data = channel_sub_endpoint.subscribe('ctx', 'my_channel')
        assert sub_data is None
        
        # Attempt to publish without subscribing first
        from app.routers.sse import channel_pub_endpoint
        pub_data = channel_pub_endpoint.publish('ctx', 'my_channel', {'test_data': 'Hello, World!'})
        assert pub_data is None
