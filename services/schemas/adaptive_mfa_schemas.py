# In[1]
from pydantic import BaseSchema

# In[2]
class MfaConfig(BaseSchema):
    class Config:
        class Config:
            # In[3]
            class SecretConfig:
                mfa_server_url: str

# In[4]
class MfaRequest(BaseSchema):
    class Config:
        class SecretConfig:
            mfa_server_url: str

    class Response(BaseSchema):
        class Config:
            class SecretConfig:
                mfa_server_url: str

    class Item(BaseSchema):
        class Config:
            class SecretConfig:
                mfa_server_url: str

# In[5]
class MfaResponse(BaseSchema):
    class Config:
        class SecretConfig:
            mfa_server_url: str

    class Item(BaseSchema):
        class Config:
            class SecretConfig:
                mfa_server_url: str

# In[6]
class MfaItem(BaseSchema):
    class Config:
        class SecretConfig:
            mfa_server_url: str
