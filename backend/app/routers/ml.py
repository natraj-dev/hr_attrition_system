from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import Optional, List
from uuid import UUID
import io

from app.db.session import get_db
from app.ml.ml_service import MLService
from app.schemas.schemas import MLTrainRequest, MLModelResponse, MLDatasetResponse, PredictionResponse, BatchPredictionRequest, MessageResponse
from app.core.dependencies import get_current_active_user, require_hr, require_any, log_audit
from app.models.user import User
from app.models.prediction import MLModel, Prediction
from app.models.notification import MLDataset

router = APIRouter(prefix="/ml", tags=["Machine Learning"])


def run_training_background(
    model_types: List[str],
    test_size: float,
    user_id,
    notes: Optional[str],
    db_url: str,
):
    """Run in background thread."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    engine = create_engine(db_url)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    try:
        service = MLService(db)
        service.train_all_models(model_types, test_size, user_id, notes)
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Background training failed: {e}")
    finally:
        db.close()


@router.post("/train", response_model=MessageResponse)
def train_models(
    request: MLTrainRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    from app.core.config import settings
    background_tasks.add_task(
        run_training_background,
        request.model_types,
        request.test_size,
        current_user.id,
        request.notes,
        settings.DATABASE_URL,
    )
    log_audit(db, current_user.id, "ML_TRAIN_STARTED", "ml_model",
              description=f"Training: {request.model_types}")
    return MessageResponse(message=f"Training started for: {', '.join(request.model_types)}. Check back shortly.")


@router.get("/models", response_model=List[MLModelResponse])
def list_models(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    models = db.query(MLModel).order_by(MLModel.created_at.desc()).all()
    return models


@router.get("/models/comparison")
def model_comparison(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    return MLService(db).get_model_comparison()


@router.get("/models/deployed", response_model=Optional[MLModelResponse])
def get_deployed_model(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    return MLService(db).get_deployed_model()


@router.get("/models/{model_id}", response_model=MLModelResponse)
def get_model(
    model_id: UUID,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    model = db.query(MLModel).filter(MLModel.id == model_id).first()
    if not model:
        raise HTTPException(404, "Model not found")
    return model


@router.post("/models/{model_id}/deploy", response_model=MLModelResponse)
def deploy_model(
    model_id: UUID,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    model = MLService(db).deploy_model(model_id)
    log_audit(db, current_user.id, "ML_MODEL_DEPLOYED",
              "ml_model", str(model_id))
    return model


@router.post("/predict/batch", response_model=dict)
def batch_predict(
    request: BatchPredictionRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    result = MLService(db).batch_predict(
        request.employee_ids, request.predict_all_active)
    log_audit(db, current_user.id, "BATCH_PREDICTION",
              description=f"Batch: {result['processed']} employees")
    return result


@router.post("/predict/employee/{employee_id}", response_model=PredictionResponse)
def predict_employee(
    employee_id: UUID,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    prediction = MLService(db).predict_for_employee(
        employee_id, current_user.id)
    log_audit(db, current_user.id, "PREDICTION_MADE",
              "employee", str(employee_id))
    return prediction


@router.get("/predictions", response_model=dict)
def list_predictions(
    employee_id: Optional[UUID] = None,
    risk_level: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    query = db.query(Prediction)
    if employee_id:
        query = query.filter(Prediction.employee_id == employee_id)
    if risk_level:
        query = query.filter(Prediction.risk_level == risk_level)
    total = query.count()
    items = query.order_by(Prediction.created_at.desc()).offset(
        (page - 1) * page_size).limit(page_size).all()
    return {
        "items": [PredictionResponse.model_validate(p).model_dump() for p in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@router.post("/datasets/upload", response_model=MLDatasetResponse)
async def upload_dataset(
    file: UploadFile = File(...),
    name: Optional[str] = None,
    description: Optional[str] = None,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    import pandas as pd
    from pathlib import Path
    from app.core.config import settings

    if not file.filename.endswith((".csv", ".xlsx", ".xls")):
        raise HTTPException(400, "Only CSV and Excel files supported")

    content = await file.read()
    upload_dir = Path(settings.UPLOAD_DIR) / "datasets"
    upload_dir.mkdir(parents=True, exist_ok=True)

    try:
        if file.filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(400, f"Cannot parse file: {e}")

    dataset_name = name or file.filename
    file_path = upload_dir / f"{dataset_name}_{file.filename}"
    with open(file_path, "wb") as f:
        f.write(content)

    # Analyze dataset
    column_info = {}
    for col in df.columns:
        column_info[col] = {
            "dtype": str(df[col].dtype),
            "null_count": int(df[col].isnull().sum()),
            "unique_count": int(df[col].nunique()),
            "sample": df[col].dropna().head(3).tolist(),
        }

    validation = {
        "has_attrition_column": "Attrition" in df.columns or "attrition" in df.columns,
        "row_count": len(df),
        "column_count": len(df.columns),
        "missing_rate": float(df.isnull().sum().sum() / (len(df) * len(df.columns))),
        "columns": list(df.columns),
    }

    dataset = MLDataset(
        name=dataset_name,
        description=description,
        file_path=str(file_path),
        file_name=file.filename,
        file_size=len(content),
        num_rows=len(df),
        num_columns=len(df.columns),
        column_info=column_info,
        validation_report=validation,
        uploaded_by_id=current_user.id,
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    return dataset


@router.get("/datasets", response_model=List[MLDatasetResponse])
def list_datasets(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    return db.query(MLDataset).order_by(MLDataset.created_at.desc()).all()


@router.get("/risk/distribution")
def risk_distribution(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    from sqlalchemy import func
    from app.models.employee import Employee
    results = db.query(
        Employee.risk_level, func.count(Employee.id).label("count")
    ).filter(
        Employee.is_deleted == False,
        Employee.risk_level != None,
    ).group_by(Employee.risk_level).all()
    return {r.risk_level: r.count for r in results}


@router.get("/analytics/overview")
def ml_analytics_overview(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    from sqlalchemy import func
    from app.models.employee import Employee
    deployed = MLService(db).get_deployed_model()
    total_predictions = db.query(func.count(Prediction.id)).scalar()
    high_risk = db.query(func.count(Employee.id)).filter(
        Employee.is_deleted == False,
        Employee.risk_level.in_(["high", "critical"])
    ).scalar()
    return {
        "deployed_model": {
            "name": deployed.name if deployed else None,
            "accuracy": deployed.accuracy if deployed else None,
            "f1_score": deployed.f1_score if deployed else None,
            "roc_auc": deployed.roc_auc if deployed else None,
        } if deployed else None,
        "total_predictions": total_predictions,
        "high_risk_employees": high_risk,
        "model_count": db.query(func.count(MLModel.id)).scalar(),
    }
