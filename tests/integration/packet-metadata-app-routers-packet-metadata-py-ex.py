from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from pydantic import BaseModel, Field
import pytest
from fastapi import HTTPException
import json
from fastapi import FastAPI

app = FastAPI()
from fastapi import FastAPI

from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import FastAPI

app = FastAPI()

class PacketStatusSchema(BaseModel):
    class Meta:
        arbitrary_types = True
    packet_id: int = Field(..., description="Packet ID")
    status: str = Field(..., description="Status of the packet")

class PacketStatusRequestSchema(BaseModel):
    packet_id: int = Field(..., description="Packet ID")

async def get_packet_status(request: Request, packet_id: int):
    # Mocking packet status
    return PacketStatusSchema(status="OK", packet_id=packet_id)

@app.get("/api/packet-metadata/status")
async def get_status(request: Request):
    packet_id = request.query_params.packet_id
    try:
        return await get_packet_status(request, packet_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=e)

@pytest.mark.parametrize(
    "query_params, status_code, response",
    [
        (
            {"packet_id": 1, "status": "OK"},
            200,
            {"packet_id": 1, "status": "OK"},
        ),
        (
            {"packet_id": 2, "status": "ERROR"},
            400,
            {"detail": "Invalid packet status"},
        ),
    ],
)
def test_get_packet_status(test_client, query_params, status_code, response):
    # Arrange
    packet_id = 1
    # Act
    res = test_client.get(
        f"/api/packet-metadata/status?packet_id={query_params['packet_id']}",
        headers={"Accept": "application/json"},
    )
    # Assert
    assert res.status_code == status_code
    assert res.json() == response
