import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Integer, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.session import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, unique=True, index=True)
    code = Column(String(50), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    manager_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # Stats (denormalized for performance)
    employee_count = Column(Integer, default=0)
    attrition_rate = Column(Float, default=0.0)
    avg_satisfaction = Column(Float, default=0.0)
    risk_score = Column(Float, default=0.0)

    # Status
    is_active = Column(Boolean, default=True)
    is_deleted = Column(Boolean, default=False)

    # Audit
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True)

    # Relationships
    employees = relationship("Employee", back_populates="department", foreign_keys="Employee.department_id")
    users = relationship("User", back_populates="department", foreign_keys="User.department_id")
    risk_scores = relationship("DepartmentRiskScore", back_populates="department", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Department {self.name}>"


class DepartmentRiskScore(Base):
    __tablename__ = "department_risk_scores"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False, index=True)
    risk_score = Column(Float, nullable=False)
    attrition_rate = Column(Float, nullable=False, default=0.0)
    avg_satisfaction = Column(Float, nullable=False, default=0.0)
    high_risk_count = Column(Integer, default=0)
    medium_risk_count = Column(Integer, default=0)
    low_risk_count = Column(Integer, default=0)
    notes = Column(Text, nullable=True)
    computed_at = Column(DateTime, default=datetime.utcnow)

    department = relationship("Department", back_populates="risk_scores")
