import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Integer, Float, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.db.session import Base
import enum


class ModelStatus(str, enum.Enum):
    TRAINING = "training"
    TRAINED = "trained"
    DEPLOYED = "deployed"
    FAILED = "failed"
    ARCHIVED = "archived"


class PredictionStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class MLModel(Base):
    __tablename__ = "ml_models"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    model_type = Column(String(50), nullable=False)  # logistic_regression, random_forest, xgboost, neural_network
    version = Column(String(20), nullable=False, default="1.0.0")
    file_path = Column(String(500), nullable=True)
    scaler_path = Column(String(500), nullable=True)
    encoder_path = Column(String(500), nullable=True)
    status = Column(Enum(ModelStatus), default=ModelStatus.TRAINING)
    is_deployed = Column(Boolean, default=False)
    is_best = Column(Boolean, default=False)

    # Performance metrics
    accuracy = Column(Float, nullable=True)
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    roc_auc = Column(Float, nullable=True)
    log_loss = Column(Float, nullable=True)
    train_samples = Column(Integer, nullable=True)
    test_samples = Column(Integer, nullable=True)

    # Training details
    training_duration_seconds = Column(Float, nullable=True)
    hyperparameters = Column(JSONB, nullable=True)
    feature_importance = Column(JSONB, nullable=True)
    confusion_matrix = Column(JSONB, nullable=True)
    classification_report = Column(JSONB, nullable=True)
    feature_names = Column(JSONB, nullable=True)
    dataset_id = Column(UUID(as_uuid=True), nullable=True)
    training_notes = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)

    # Audit
    trained_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    predictions = relationship("Prediction", back_populates="model")
    trained_by = relationship("User", foreign_keys=[trained_by_id])

    def __repr__(self):
        return f"<MLModel {self.name} v{self.version} ({self.status})>"


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True, index=True)
    model_id = Column(UUID(as_uuid=True), ForeignKey("ml_models.id"), nullable=False, index=True)
    predicted_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # Prediction results
    attrition_probability = Column(Float, nullable=False)
    predicted_attrition = Column(Boolean, nullable=False)
    risk_level = Column(String(20), nullable=False)  # low, medium, high, critical
    confidence_score = Column(Float, nullable=True)
    status = Column(Enum(PredictionStatus), default=PredictionStatus.COMPLETED)

    # Input/Output data
    input_features = Column(JSONB, nullable=True)
    shap_values = Column(JSONB, nullable=True)
    top_risk_factors = Column(JSONB, nullable=True)
    recommendations = Column(JSONB, nullable=True)

    # Batch info
    batch_id = Column(String(100), nullable=True, index=True)
    is_batch = Column(Boolean, default=False)

    # Validation
    actual_attrition = Column(Boolean, nullable=True)
    was_correct = Column(Boolean, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    employee = relationship("Employee", back_populates="predictions")
    model = relationship("MLModel", back_populates="predictions")
    predicted_by = relationship("User", foreign_keys=[predicted_by_id])


class RiskScore(Base):
    __tablename__ = "risk_scores"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    score = Column(Float, nullable=False)
    level = Column(String(20), nullable=False)
    factors = Column(JSONB, nullable=True)
    trend = Column(String(20), nullable=True)  # increasing, decreasing, stable
    previous_score = Column(Float, nullable=True)
    score_change = Column(Float, nullable=True)
    computed_at = Column(DateTime, default=datetime.utcnow, index=True)
    valid_until = Column(DateTime, nullable=True)

    employee = relationship("Employee", back_populates="risk_scores")
