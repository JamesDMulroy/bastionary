from pydantic import BaseModel, EmailStr


class LoginParams(BaseModel):
    email: EmailStr
    password: str
    captcha_token: str | None = None


class RegisterParams(BaseModel):
    email: EmailStr
    username: str
    password: str
    display_name: str | None = None
    captcha_token: str | None = None


class LogoutParams(BaseModel):
    refresh_token: str | None = None


class RefreshParams(BaseModel):
    refresh_token: str


class ForgotPasswordParams(BaseModel):
    email: EmailStr


class ResetPasswordParams(BaseModel):
    token: str
    new_password: str


class VerifyEmailParams(BaseModel):
    token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class MfaCodeParams(BaseModel):
    code: str


class MfaValidateParams(BaseModel):
    mfa_token: str
    code: str
