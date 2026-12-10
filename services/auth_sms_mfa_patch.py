async def check_sms_mfa(user, otp_code) -> dict | None:
    if not getattr(user, "phone_verified", False):
        return None
    metadata = getattr(user, "metadata_json", None) or {}
    sms_mfa = metadata.get("sms_mfa", {}) or {}
    if not sms_mfa.get("enrolled"):
        return None
    if otp_code:
        return None
    phone = getattr(user, "phone_number", "") or ""
    if len(phone) >= 4:
        phone_masked = ("*" * (len(phone) - 4)) + phone[-4:]
    else:
        phone_masked = "***"
    return {"mfa_required": True, "mfa_method": "sms", "phone_masked": phone_masked}
