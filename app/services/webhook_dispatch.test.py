# pytest
import numpy as np
from webhook import webhook_dispatch
from webhook import util, types

def test_webhook_dispatch(happy):
    data = np.array([[1, 2], [3, 4]])
    response = webhook_dispatch(data, 'example_url')
    assert response.shape == data.shape

def test_webhook_dispatch_empty(happy):
    response = webhook_dispatch(np.array([]))
    assert response == []

def test_webhook_dispatch_invalid_types():
    data = np.array([[1, 2], [3, 4]])
    with pytest.raises(util.WebhookTypeError):
        webhook_dispatch(data, 'invalid_type')
