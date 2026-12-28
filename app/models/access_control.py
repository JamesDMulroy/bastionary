from database import Base
from sqlalchemy import JSON, Boolean, Column, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship


class AccessPolicy(Base):
    __tablename__ = "access_policies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    effect = Column(String, nullable=False)
    resource = Column(String, nullable=False)
    action = Column(String, nullable=False)
    conditions_json = Column(JSON, nullable=True)
    priority = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<AccessPolicy {self.name}>"

class RoleAssignment(Base):
    __tablename__ = "role_assignments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    role_id = Column(String(36), ForeignKey("roles.id"), nullable=False)
    valid_from = Column(DateTime, nullable=True)
    valid_until = Column(DateTime, nullable=True)
    conditions_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=func.now())

    user = relationship("User", back_populates="role_assignments")
    role = relationship("Role", back_populates="role_assignments")

    def __repr__(self):
        return f"<RoleAssignment {self.id}>"


class AccessRule(Base):
    __tablename__ = "access_rules"

    id = Column(Integer, primary_key=True, index=True)
    rule_type = Column(String, nullable=False)  # "whitelist" or "blacklist"
    ip_or_cidr = Column(String, nullable=False)
    reason = Column(String, nullable=True)
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<AccessRule {self.rule_type}:{self.ip_or_cidr}>"


class AccessBan(Base):
    __tablename__ = "access_bans"

    id = Column(Integer, primary_key=True, index=True)
    ip = Column(String, nullable=False, index=True)
    reason = Column(String, nullable=True)
    ban_count = Column(Integer, default=1)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<AccessBan {self.ip}>"


class AccessLog(Base):
    __tablename__ = "access_logs"

    id = Column(Integer, primary_key=True, index=True)
    ip = Column(String, nullable=False, index=True)
    action = Column(String, nullable=False)  # "allow", "block", "ban"
    reason = Column(String, nullable=True)
    endpoint = Column(String, nullable=True)
    timestamp = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<AccessLog {self.ip}:{self.action}>"
