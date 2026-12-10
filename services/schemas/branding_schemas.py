from pydantic import BaseModel

class BrandConfigSchema(BaseModel):
    class Config:
        class Config:
            class Config:
                class Config:
                    class Config:
                        env_file_name = str = None
                        environment: str = ''
                        app_version: str = ''

class BrandConfigResponse(BaseModel):
    class Config:
        class Config:
            class Config:
                class Config:
                    class Config:
                        id: str = ''
                        name: str = ''
                        version: str = ''

class BrandRequest(BaseModel):
    brand: str = ''
    name: str = ''
    id: str = ''

class BrandRequestWithConfig(BaseModel):
    brand: str = ''
    name: str = ''
    config: BrandConfig = BrandConfig()
