from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from uuid import UUID
from app.models.employee import EmploymentStatus, Gender, MaritalStatus, EducationLevel


class EmployeeBase(BaseModel):
    employee_id: str
    first_name: str
    last_name: str
    email: EmailStr
    phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    marital_status: Optional[MaritalStatus] = None
    education_level: Optional[EducationLevel] = None
    education_field: Optional[str] = None
    num_dependents: int = 0
    department_id: UUID
    job_role: str
    job_level: int = 1
    hire_date: date
    monthly_income: float
    hourly_rate: Optional[float] = None
    daily_rate: Optional[float] = None
    salary_hike_percent: float = 0.0
    stock_option_level: int = 0
    business_travel: str = "Non-Travel"
    distance_from_home: int = 0
    remote_work_percent: int = 0
    overtime: bool = False
    standard_hours: int = 40
    job_satisfaction: float = 3.0
    environment_satisfaction: float = 3.0
    relationship_satisfaction: float = 3.0
    work_life_balance: float = 3.0
    job_involvement: float = 3.0
    manager_rating: float = 3.0
    performance_rating: float = 3.0
    num_projects: int = 0
    training_times_last_year: int = 0
    total_working_years: int = 0
    num_companies_worked: int = 0
    years_at_company: float = 0.0
    years_in_current_role: float = 0.0
    years_since_last_promotion: float = 0.0
    years_with_curr_manager: float = 0.0
    location: Optional[str] = None
    country: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("job_satisfaction", "environment_satisfaction", "relationship_satisfaction",
                     "work_life_balance", "job_involvement", "manager_rating", "performance_rating")
    @classmethod
    def validate_rating(cls, v):
        if not 1.0 <= v <= 5.0:
            raise ValueError("Rating must be between 1 and 5")
        return v

    @field_validator("monthly_income")
    @classmethod
    def validate_income(cls, v):
        if v < 0:
            raise ValueError("Monthly income cannot be negative")
        return v


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    department_id: Optional[UUID] = None
    job_role: Optional[str] = None
    job_level: Optional[int] = None
    monthly_income: Optional[float] = None
    salary_hike_percent: Optional[float] = None
    stock_option_level: Optional[int] = None
    business_travel: Optional[str] = None
    distance_from_home: Optional[int] = None
    remote_work_percent: Optional[int] = None
    overtime: Optional[bool] = None
    job_satisfaction: Optional[float] = None
    environment_satisfaction: Optional[float] = None
    relationship_satisfaction: Optional[float] = None
    work_life_balance: Optional[float] = None
    job_involvement: Optional[float] = None
    manager_rating: Optional[float] = None
    performance_rating: Optional[float] = None
    num_projects: Optional[int] = None
    training_times_last_year: Optional[int] = None
    employment_status: Optional[EmploymentStatus] = None
    termination_date: Optional[date] = None
    termination_reason: Optional[str] = None
    location: Optional[str] = None
    notes: Optional[str] = None


class EmployeeResponse(BaseModel):
    id: UUID
    employee_id: str
    first_name: str
    last_name: str
    full_name: str
    email: str
    phone: Optional[str]
    date_of_birth: Optional[date]
    gender: Optional[Gender]
    marital_status: Optional[MaritalStatus]
    education_level: Optional[EducationLevel]
    education_field: Optional[str]
    num_dependents: int
    department_id: UUID
    department_name: Optional[str] = None
    job_role: str
    job_level: int
    hire_date: date
    years_at_company: float
    years_in_current_role: float
    years_since_last_promotion: float
    years_with_curr_manager: float
    employment_status: EmploymentStatus
    monthly_income: float
    salary_hike_percent: float
    stock_option_level: int
    business_travel: str
    distance_from_home: int
    remote_work_percent: int
    overtime: bool
    job_satisfaction: float
    environment_satisfaction: float
    relationship_satisfaction: float
    work_life_balance: float
    job_involvement: float
    manager_rating: float
    performance_rating: float
    num_projects: int
    training_times_last_year: int
    total_working_years: int
    num_companies_worked: int
    attrition: bool
    risk_score: Optional[float]
    risk_level: Optional[str]
    location: Optional[str]
    country: Optional[str]
    age: Optional[int]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EmployeeListResponse(BaseModel):
    id: UUID
    employee_id: str
    full_name: str
    email: str
    department_name: Optional[str] = None
    job_role: str
    job_level: int
    monthly_income: float
    employment_status: EmploymentStatus
    attrition: bool
    risk_score: Optional[float]
    risk_level: Optional[str]
    hire_date: date
    performance_rating: float
    created_at: datetime

    model_config = {"from_attributes": True}


class EmployeeBulkCreate(BaseModel):
    employees: List[EmployeeCreate]


class EmployeeFilter(BaseModel):
    department_id: Optional[UUID] = None
    employment_status: Optional[EmploymentStatus] = None
    job_role: Optional[str] = None
    min_income: Optional[float] = None
    max_income: Optional[float] = None
    attrition: Optional[bool] = None
    risk_level: Optional[str] = None
    search: Optional[str] = None


class EmployeeStats(BaseModel):
    total_employees: int
    active_employees: int
    attrition_count: int
    attrition_rate: float
    avg_satisfaction: float
    avg_performance: float
    avg_income: float
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    dept_breakdown: List[Dict[str, Any]]
    role_breakdown: List[Dict[str, Any]]
    tenure_breakdown: List[Dict[str, Any]]
