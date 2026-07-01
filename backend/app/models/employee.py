import uuid
from datetime import datetime, date
from sqlalchemy import Column, String, Boolean, DateTime, Date, Text, ForeignKey, Integer, Float, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.db.session import Base
import enum


class EmploymentStatus(str, enum.Enum):
    ACTIVE = "active"
    RESIGNED = "resigned"
    TERMINATED = "terminated"
    RETIRED = "retired"
    ON_LEAVE = "on_leave"


class Gender(str, enum.Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"


class MaritalStatus(str, enum.Enum):
    SINGLE = "single"
    MARRIED = "married"
    DIVORCED = "divorced"
    WIDOWED = "widowed"


class EducationLevel(str, enum.Enum):
    HIGH_SCHOOL = "high_school"
    ASSOCIATE = "associate"
    BACHELOR = "bachelor"
    MASTER = "master"
    PHD = "phd"
    OTHER = "other"


class Employee(Base):
    __tablename__ = "employees"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(String(50), unique=True, nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(20), nullable=True)

    # Demographics
    date_of_birth = Column(Date, nullable=True)
    gender = Column(Enum(Gender), nullable=True)
    marital_status = Column(Enum(MaritalStatus), nullable=True)
    education_level = Column(Enum(EducationLevel), nullable=True)
    education_field = Column(String(100), nullable=True)
    num_dependents = Column(Integer, default=0)

    # Employment
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False, index=True)
    job_role = Column(String(100), nullable=False)
    job_level = Column(Integer, default=1)
    hire_date = Column(Date, nullable=False)
    years_at_company = Column(Float, default=0.0)
    years_in_current_role = Column(Float, default=0.0)
    years_since_last_promotion = Column(Float, default=0.0)
    years_with_curr_manager = Column(Float, default=0.0)
    employment_status = Column(Enum(EmploymentStatus), default=EmploymentStatus.ACTIVE, index=True)
    termination_date = Column(Date, nullable=True)
    termination_reason = Column(String(255), nullable=True)

    # Compensation
    monthly_income = Column(Float, nullable=False, default=0.0)
    hourly_rate = Column(Float, nullable=True)
    daily_rate = Column(Float, nullable=True)
    salary_hike_percent = Column(Float, default=0.0)
    stock_option_level = Column(Integer, default=0)

    # Work conditions
    business_travel = Column(String(50), default="Non-Travel")
    distance_from_home = Column(Integer, default=0)
    remote_work_percent = Column(Integer, default=0)
    overtime = Column(Boolean, default=False)
    standard_hours = Column(Integer, default=40)

    # Satisfaction metrics (1-5 scale)
    job_satisfaction = Column(Float, default=3.0)
    environment_satisfaction = Column(Float, default=3.0)
    relationship_satisfaction = Column(Float, default=3.0)
    work_life_balance = Column(Float, default=3.0)
    job_involvement = Column(Float, default=3.0)
    manager_rating = Column(Float, default=3.0)

    # Performance
    performance_rating = Column(Float, default=3.0)
    last_performance_review = Column(Date, nullable=True)
    num_projects = Column(Integer, default=0)
    training_times_last_year = Column(Integer, default=0)
    total_working_years = Column(Integer, default=0)
    num_companies_worked = Column(Integer, default=0)

    # Attrition tracking
    attrition = Column(Boolean, default=False, index=True)
    attrition_date = Column(Date, nullable=True)
    risk_score = Column(Float, nullable=True, index=True)
    risk_level = Column(String(20), nullable=True)

    # Location
    location = Column(String(255), nullable=True)
    country = Column(String(100), nullable=True)

    # Additional metadata
    notes = Column(Text, nullable=True)
    custom_fields = Column(JSONB, nullable=True, default=dict)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    deleted_at = Column(DateTime, nullable=True)

    # Audit
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    department = relationship("Department", back_populates="employees", foreign_keys=[department_id])
    predictions = relationship("Prediction", back_populates="employee", cascade="all, delete-orphan")
    risk_scores = relationship("RiskScore", back_populates="employee", cascade="all, delete-orphan")

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def age(self):
        if self.date_of_birth:
            today = date.today()
            return (today - self.date_of_birth).days // 365
        return None

    def __repr__(self):
        return f"<Employee {self.employee_id}: {self.full_name}>"
