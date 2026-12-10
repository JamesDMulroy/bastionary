# Captcha model schema
from pydantic import BaseModel, Field

class CaptchaRequest(BaseModel):
    image: str = Field(alias='image', description='Base64 encoded image string')
    key: str = Field(alias='key', description='Unique key for the captcha')
    action: str = Field(alias='action', description='Action to perform')

class CaptchaResponse(BaseModel):
    success: bool = Field(alias='success', description='Whether the captcha was solved successfully')
    solution: str = Field(alias='solution', description='Base64 encoded solution string')

class CaptchaConfig(BaseModel):
    timeout: int = Field(alias='timeout', description='Time to wait for the captcha response')
    width: int = Field(alias='width', description='Width of the captcha image')
    height: int = Field(alias='height', description='Height of the captcha image')
