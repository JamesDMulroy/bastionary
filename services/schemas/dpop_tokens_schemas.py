from pydantic import BaseModel

class Token(BaseModel):
    id: int
    name: str
    category: str

class TokenList(BaseModel):
    tokens: List[Token]

class TokenRequestSchema(BaseModel):
    token: Token

class TokenResponseSchema(BaseModel):
    tokens: List[Token]

class TokenConfigSchema(BaseModel):
    token_limit: int = 10
