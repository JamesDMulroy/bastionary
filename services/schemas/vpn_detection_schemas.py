class BaseReq:
    class Meta:
        title: str
        description: str
        version: float
        type: str

class BaseRes:
    class Meta:
        status: int
        message: str
        version: float

class ConfigReq(BaseReq):
    name: str
    ip: str
    port: int

class ConfigRes(BaseRes):
    status: int
    message: str
    config: ConfigReq = BaseReq()
