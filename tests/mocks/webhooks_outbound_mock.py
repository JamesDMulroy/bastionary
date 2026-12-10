import numpy as np
from dataclasses import dataclass
from typing import Any, Dict

from webhooks_outbound import WebhooksOutbound

# Mock factory for WebhooksOutbound class

factory = {
    'create': WebhooksOutboundFactory,
    'create_with_request': WebhooksOutboundFactoryWithRequest,
    'create_with_request_and_response': WebhooksOutboundFactoryWithRequestAndResponse,
}

def create(
        webhook_id: int,
        webhook_type: str,
        webhook_url: str,
        webhook_data: Dict[str, Any],
        headers: Dict[str, str] = None
) -> WebhooksOutbound:
    return WebhooksOutbound(
        id=webhook_id,
        type=webhook_type,
        url=webhook_url,
        data=webhook_data,
        headers=headers
    )

def create_with_request(
        webhook_id: int,
        request: Any,
        webhook_type: str,
        webhook_url: str,
        webhook_data: Dict[str, Any] = None
) -> WebhooksOutbound:
    return WebhooksOutbound(
        id=webhook_id,
        request=request,
        type=webhook_type,
        url=webhook_url,
        data=webhook_data
    )

def create_with_request_and_response(
        webhook_id: int,
        request: Any,
        response: Any,
        webhook_type: str,
        webhook_url: str,
        webhook_data: Dict[str, Any] = None
) -> WebhooksOutbound:
    return WebhooksOutbound(
        id=webhook_id,
        request=request,
        response=response,
        type=webhook_type,
        url=webhook_url,
        data=webhook_data
    )

def WebhooksOutboundFactory(
    webhook_id: int,
    request: Any,
    webhook_type: str,
    url: str,
    data: Dict[str, Any] = None
) -> WebhooksOutbound:
    return WebhooksOutbound(
        id=webhook_id,
        request=request,
        type=webhook_type,
        url=url,
        data=data
    )

def WebhooksOutboundFactoryWithRequest(
    webhook_id: int,
    request: Any,
    webhook_type: str,
    url: str,
    data: Dict[str, Any] = None
) -> WebhooksOutbound:
    return WebhooksOutbound(
        id=webhook_id,
        request=request,
        type=webhook_type,
        url=url,
        data=data
    )

def WebhooksOutboundFactoryWithRequestAndResponse(
    webhook_id: int,
    request: Any,
    response: Any,
    webhook_type: str,
    url: str,
    data: Dict[str, Any] = None
) -> WebhooksOutbound:
    return WebhooksOutbound(
        id=webhook_id,
        request=request,
        response=response,
        type=webhook_type,
        url=url,
        data=data
    )
