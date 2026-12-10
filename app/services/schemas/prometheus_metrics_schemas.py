# from pydantic import BaseModel
# from typing import Dict, List

# class PrometheusConfig(BaseModel):
#     class Config:
#         orm = True
#         validate = True
#     class Config:
#         from pydantic import validator as _  # noqa: N801
#
#         def __init__(self):
#             super().__init__()
#             self._set_default_values()
#         def _set_default_values(self):
#             if self.metrics:  # pragma: no cover
#                 self.metrics = {}
#             self.namespace = "default"
#             self.service_name = "default"
#             self.port = 9090
#             self.scheme = "http"
#
#         @validator
#         def metrics(cls, v):
#             return v
#
#         @validator
#         def namespace(cls, v):
#             return v
#
#         @validator
#         def service_name(cls, v):
#             return v
#
#         @validator
#         def port(cls, v):
#             return v
#
#         @validator
#         def scheme(cls, v):
#             return v

# class PrometheusRequest(BaseModel):
#     class Config:
#         orm = True
#         validate = True
#     class Config:
#         from pydantic import validator as _  # noqa: N801
#
#         @property
#         def is_enabled(self) -> bool:
#             return self.enabled
#         def __init__(self):
#             super().__init__()
#             self._set_default_values()
#         def _set_default_values(self):
#             self.enabled = True
#             self.namespace = "default"
#             self.service_name = "default"
#             self.port = 9090
#             self.scheme = "http"
#             self.timeout = 5
#             self.interval = 5
#             self.metrics = {}
#
#         @validator
#         def enabled(cls, v):
#             return v
#
#         @validator
#         def namespace(cls, v):
#             return v
#
#         @validator
#         def service_name(cls, v):
#             return v
#
#         @validator
#         def port(cls, v):
#             return v
#
#         @validator
#         def scheme(cls, v):
#             return v
#
#         @validator
#         def timeout(cls, v):
#             return v
#
#         @validator
#         def interval(cls, v):
#             return v

# class PrometheusResponse(BaseModel):
#     class Config:
#         orm = True
#         validate = True
#     class Config:
#         from pydantic import validator as _  # noqa: N801
#
#         @property
#         def is_ok(self) -> bool:
#             return self.status_code == 200
#         def __init__(self):
#             super().__init__()
#             self._set_default_values()
#         def _set_default_values(self):
#             self.status_code = 0
#             self.metrics = []
#             self.data = {}
#
#         @validator
#         def status_code(cls, v):
#             return v
#
#         @validator
#         def metrics(cls, v):
#             return v
