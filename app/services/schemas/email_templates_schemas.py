from pydantic import BaseModel
from typing import Optional

class EmailTemplate(BaseModel):
    id: str
    template_type: str
    subject: str
    body: str
    html: str
    variables: Optional[dict]
    created_at: int

class EmailTemplateConfig(BaseModel):
    default_template: EmailTemplate

class EmailTemplateResponse(BaseModel):
    data: EmailTemplate
    success: bool
    error: Optional[str]

class ListEmailTemplatesResponse(BaseModel):
    data: list[EmailTemplate]
    success: bool
    error: Optional[str]
