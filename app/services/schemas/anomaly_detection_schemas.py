from pydantic import BaseModel

class AnomalyConfig(BaseModel):
    model_type: str
    model_config: dict
    input_type: str
    output_type: str

class AnomalyDetectionRequest(BaseModel):
    input_data: dict

class AnomalyDetectionResponse(BaseModel):
    anomaly_score: float
    anomaly_label: str
    anomaly_type: str

class AnomalyDetectionModel(BaseModel):
    model_type: str
    model_config: AnomalyConfig
    anomaly_type: str
