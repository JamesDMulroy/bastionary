import pytest
from fastapi import status
from fastapi import HTTPException
from src import main

@pytest.mark.parametrize("test_name", ["happy", "sad"])
def test_threat_intel_score_status(test_name, client, mock):
    data = {"status": "OK"}
    if test_name == "happy":
        result = client.get("/api/threat-intel-score/status")
        assert result.status_code == status.HTTP_200_OK
    else:
        with pytest.raises(HTTPException):
            result = client.get("/api/threat-intel-score/status")
