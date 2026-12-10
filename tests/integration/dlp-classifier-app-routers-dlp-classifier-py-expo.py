"""
# tests/test_integration_dlp_classifier.py
# integration tests for dlp_classifier router
"""

from fastapi import HTTPException

from fastapi.test import get_client, assert_this

client = get_client('http://localhost:8000/api/dlp-classifier/status')

async def test_dlp_classifier_status():
    # GET /api/dlp-classifier/status success
    response = await client.get('/')
    assert response.status_code == 200

async def test_dlp_classifier_status_404():
    # GET /api/dlp-classifier/status with invalid path
    response = await client.get('/invalid_path')
    assert response.status_code == 404
