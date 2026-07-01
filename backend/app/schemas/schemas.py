from pydantic import BaseModel, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID
from app.models.prediction import ModelStatus, PredictionStatus
from app.models.notification import ReportType, ReportFormat


# ─── Department Schemas ───────────────────────────────────────────────────────

class DepartmentBase(BaseModel):
    name: str
    code: str
    description: Optional[str] = None


class DepartmentCreate(DepartmentBase):
    manager_id: Optional[UUID] = None


class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None
    manager_id: Optional[UUID] = None
    is_active: Optional[bool] = None


class DepartmentResponse(BaseModel):
    id: UUID
    name: str
    code: str
    description: Optional[str]
    manager_id: Optional[UUID]
    employee_count: int
    attrition_rate: float
    avg_satisfaction: float
    risk_score: float
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── ML Model Schemas ─────────────────────────────────────────────────────────

class MLModelResponse(BaseModel):
    id: UUID
    name: str
    model_type: str
    version: str
    status: ModelStatus
    is_deployed: bool
    is_best: bool
    accuracy: Optional[float]
    precision: Optional[float]
    recall: Optional[float]
    f1_score: Optional[float]
    roc_auc: Optional[float]
    train_samples: Optional[int]
    test_samples: Optional[int]
    training_duration_seconds: Optional[float]
    hyperparameters: Optional[Dict[str, Any]]
    feature_importance: Optional[Dict[str, Any]]
    confusion_matrix: Optional[Dict[str, Any]]
    feature_names: Optional[List[str]]
    training_notes: Optional[str]
    error_message: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class MLTrainRequest(BaseModel):
    model_types: List[str] = ["logistic_regression", "random_forest", "xgboost", "neural_network"]
    dataset_id: Optional[UUID] = None
    test_size: float = 0.2
    auto_deploy_best: bool = True
    notes: Optional[str] = None

    @field_validator("test_size")
    @classmethod
    def validate_test_size(cls, v):
        if not 0.1 <= v <= 0.5:
            raise ValueError("Test size must be between 0.1 and 0.5")
        return v


class MLDatasetResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    file_name: Optional[str]
    file_size: Optional[int]
    num_rows: Optional[int]
    num_columns: Optional[int]
    column_info: Optional[Dict[str, Any]]
    validation_report: Optional[Dict[str, Any]]
    is_processed: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Prediction Schemas ───────────────────────────────────────────────────────

class PredictionRequest(BaseModel):
    employee_id: Optional[UUID] = None
    input_data: Optional[Dict[str, Any]] = None  # for manual prediction without employee


class BatchPredictionRequest(BaseModel):
    employee_ids: Optional[List[UUID]] = None
    predict_all_active: bool = False


class PredictionResponse(BaseModel):
    id: UUID
    employee_id: Optional[UUID]
    model_id: UUID
    attrition_probability: float
    predicted_attrition: bool
    risk_level: str
    confidence_score: Optional[float]
    top_risk_factors: Optional[List[Dict[str, Any]]]
    recommendations: Optional[List[str]]
    shap_values: Optional[Dict[str, Any]]
    created_at: datetime

    model_config = {"from_attributes": True}


class RiskScoreResponse(BaseModel):
    id: UUID
    employee_id: UUID
    score: float
    level: str
    factors: Optional[Dict[str, Any]]
    trend: Optional[str]
    previous_score: Optional[float]
    score_change: Optional[float]
    computed_at: datetime

    model_config = {"from_attributes": True}


# ─── Notification Schemas ─────────────────────────────────────────────────────

class NotificationResponse(BaseModel):
    id: UUID
    type: str
    title: str
    message: str
    data: Optional[Dict[str, Any]]
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Report Schemas ───────────────────────────────────────────────────────────

class ReportCreateRequest(BaseModel):
    name: str
    report_type: ReportType
    format: ReportFormat = ReportFormat.PDF
    description: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    is_scheduled: bool = False
    schedule_cron: Optional[str] = None


class ReportResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    report_type: ReportType
    format: ReportFormat
    status: str
    file_size: Optional[int]
    is_scheduled: bool
    schedule_cron: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]

    model_config = {"from_attributes": True}


# ─── Analytics Schemas ────────────────────────────────────────────────────────

class AnalyticsDashboard(BaseModel):
    total_employees: int
    active_employees: int
    attrition_rate: float
    avg_risk_score: float
    high_risk_employees: int
    predictions_today: int
    model_accuracy: Optional[float]
    recent_predictions: List[Dict[str, Any]]
    dept_risk_breakdown: List[Dict[str, Any]]
    attrition_trend: List[Dict[str, Any]]
    satisfaction_overview: Dict[str, float]
    risk_distribution: Dict[str, int]


class AIRecommendationRequest(BaseModel):
    employee_id: Optional[UUID] = None
    department_id: Optional[UUID] = None
    context: Optional[str] = None
    recommendation_type: str = "retention"  # retention, promotion, salary, summary


class AIRecommendationResponse(BaseModel):
    recommendation_type: str
    content: str
    generated_at: datetime
    employee_id: Optional[UUID] = None
    department_id: Optional[UUID] = None


# ─── Audit Log Schemas ────────────────────────────────────────────────────────

class AuditLogResponse(BaseModel):
    id: UUID
    user_id: Optional[UUID]
    action: str
    resource_type: Optional[str]
    resource_id: Optional[str]
    description: Optional[str]
    ip_address: Optional[str]
    severity: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Common Schemas ───────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int


class MessageResponse(BaseModel):
    message: str
    success: bool = True
    data: Optional[Any] = None
