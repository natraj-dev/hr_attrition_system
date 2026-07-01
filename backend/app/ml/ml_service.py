
import time
import logging
import pickle
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from uuid import UUID, uuid4
from pathlib import Path
from sqlalchemy.orm import Session

from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, log_loss, confusion_matrix, classification_report
)
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
import xgboost as xgb

from app.core.config import settings
from app.models.prediction import MLModel, Prediction, RiskScore, ModelStatus, PredictionStatus
from app.models.employee import Employee, EmploymentStatus
from app.models.notification import Notification, NotificationType

logger = logging.getLogger(__name__)

FEATURE_COLUMNS = [
    "age", "distance_from_home", "job_level", "monthly_income",
    "num_companies_worked", "overtime_encoded", "performance_rating",
    "total_working_years", "training_times_last_year", "years_at_company",
    "years_in_current_role", "years_since_last_promotion", "years_with_curr_manager",
    "job_satisfaction", "environment_satisfaction", "relationship_satisfaction",
    "work_life_balance", "job_involvement", "salary_hike_percent", "stock_option_level",
    "num_dependents", "remote_work_percent", "num_projects",
    "business_travel_encoded", "education_level_encoded",
]

CATEGORICAL_MAPPINGS = {
    "overtime": {"No": 0, "Yes": 1, "False": 0, "True": 1},
    "business_travel": {"Non-Travel": 0, "Travel_Rarely": 1, "Travel_Frequently": 2},
    "education_level": {"high_school": 1, "associate": 2, "bachelor": 3, "master": 4, "phd": 5, "other": 2},
}


class MLService:
    def __init__(self, db: Session):
        self.db = db
        self.models_dir = Path(settings.ML_MODELS_DIR)
        self.models_dir.mkdir(parents=True, exist_ok=True)

    def get_training_data_from_db(self) -> pd.DataFrame:
        employees = self.db.query(Employee).filter(
            Employee.is_deleted == False
        ).all()
        if len(employees) < 10:
            return self._generate_synthetic_data()

        records = []
        for emp in employees:
            age = emp.age or 30
            records.append({
                "age": age,
                "distance_from_home": emp.distance_from_home or 0,
                "job_level": emp.job_level or 1,
                "monthly_income": emp.monthly_income or 3000,
                "num_companies_worked": emp.num_companies_worked or 0,
                "overtime_encoded": 1 if emp.overtime else 0,
                "performance_rating": emp.performance_rating or 3,
                "total_working_years": emp.total_working_years or 0,
                "training_times_last_year": emp.training_times_last_year or 0,
                "years_at_company": emp.years_at_company or 0,
                "years_in_current_role": emp.years_in_current_role or 0,
                "years_since_last_promotion": emp.years_since_last_promotion or 0,
                "years_with_curr_manager": emp.years_with_curr_manager or 0,
                "job_satisfaction": emp.job_satisfaction or 3,
                "environment_satisfaction": emp.environment_satisfaction or 3,
                "relationship_satisfaction": emp.relationship_satisfaction or 3,
                "work_life_balance": emp.work_life_balance or 3,
                "job_involvement": emp.job_involvement or 3,
                "salary_hike_percent": emp.salary_hike_percent or 0,
                "stock_option_level": emp.stock_option_level or 0,
                "num_dependents": emp.num_dependents or 0,
                "remote_work_percent": emp.remote_work_percent or 0,
                "num_projects": emp.num_projects or 0,
                "business_travel_encoded": CATEGORICAL_MAPPINGS["business_travel"].get(
                    emp.business_travel or "Non-Travel", 0
                ),
                "education_level_encoded": CATEGORICAL_MAPPINGS["education_level"].get(
                    emp.education_level.value if emp.education_level else "bachelor", 3
                ),
                "attrition": 1 if emp.attrition else 0,
            })
        return pd.DataFrame(records)

    def _generate_synthetic_data(self, n_samples: int = 500) -> pd.DataFrame:
        """Generate synthetic IBM HR-like dataset for demo purposes."""
        np.random.seed(42)
        n = n_samples
        data = {
            "age": np.random.randint(18, 60, n),
            "distance_from_home": np.random.randint(1, 30, n),
            "job_level": np.random.randint(1, 6, n),
            "monthly_income": np.random.randint(1000, 20000, n),
            "num_companies_worked": np.random.randint(0, 10, n),
            "overtime_encoded": np.random.randint(0, 2, n),
            "performance_rating": np.random.randint(1, 5, n),
            "total_working_years": np.random.randint(0, 35, n),
            "training_times_last_year": np.random.randint(0, 6, n),
            "years_at_company": np.random.randint(0, 20, n),
            "years_in_current_role": np.random.randint(0, 15, n),
            "years_since_last_promotion": np.random.randint(0, 10, n),
            "years_with_curr_manager": np.random.randint(0, 15, n),
            "job_satisfaction": np.random.randint(1, 5, n),
            "environment_satisfaction": np.random.randint(1, 5, n),
            "relationship_satisfaction": np.random.randint(1, 5, n),
            "work_life_balance": np.random.randint(1, 5, n),
            "job_involvement": np.random.randint(1, 5, n),
            "salary_hike_percent": np.random.randint(10, 25, n),
            "stock_option_level": np.random.randint(0, 4, n),
            "num_dependents": np.random.randint(0, 5, n),
            "remote_work_percent": np.random.randint(0, 100, n),
            "num_projects": np.random.randint(1, 10, n),
            "business_travel_encoded": np.random.randint(0, 3, n),
            "education_level_encoded": np.random.randint(1, 6, n),
        }
        df = pd.DataFrame(data)
        # Create attrition based on risk factors (realistic patterns)
        risk = (
            (df["overtime_encoded"] * 0.3) +
            (df["job_satisfaction"] < 3).astype(float) * 0.25 +
            (df["work_life_balance"] < 2).astype(float) * 0.2 +
            (df["years_at_company"] < 2).astype(float) * 0.15 +
            (df["distance_from_home"] > 20).astype(float) * 0.1 +
            np.random.normal(0, 0.1, n)
        )
        df["attrition"] = (risk > 0.5).astype(int)
        return df

    def preprocess_data(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray, List[str]]:
        feature_cols = [c for c in FEATURE_COLUMNS if c in df.columns]
        missing_cols = [c for c in FEATURE_COLUMNS if c not in df.columns]
        for col in missing_cols:
            df[col] = 0

        X = df[FEATURE_COLUMNS].copy()
        y = df["attrition"].values

        # Handle missing values
        imputer = SimpleImputer(strategy="median")
        X_imputed = imputer.fit_transform(X)

        return X_imputed, y, FEATURE_COLUMNS

    def train_all_models(
        self,
        model_types: List[str],
        test_size: float = 0.2,
        user_id: Optional[UUID] = None,
        notes: Optional[str] = None,
    ) -> List[MLModel]:
        df = self.get_training_data_from_db()
        X, y, feature_names = self.preprocess_data(df)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )

        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        trained_models = []
        best_model = None
        best_f1 = -1

        for model_type in model_types:
            try:
                ml_model_record = MLModel(
                    name=self._get_model_name(model_type),
                    model_type=model_type,
                    version=f"1.0.{int(time.time())}",
                    status=ModelStatus.TRAINING,
                    train_samples=len(X_train),
                    test_samples=len(X_test),
                    trained_by_id=user_id,
                    training_notes=notes,
                    feature_names=feature_names,
                )
                self.db.add(ml_model_record)
                self.db.flush()

                start_time = time.time()
                model, metrics, feature_imp = self._train_single_model(
                    model_type, X_train_scaled, X_test_scaled, y_train, y_test
                )
                duration = time.time() - start_time

                # Save model and scaler
                model_path = str(self.models_dir /
                                 f"{ml_model_record.id}_model.pkl")
                scaler_path = str(self.models_dir /
                                  f"{ml_model_record.id}_scaler.pkl")
                with open(model_path, "wb") as f:
                    pickle.dump(model, f)
                with open(scaler_path, "wb") as f:
                    pickle.dump(scaler, f)

                ml_model_record.file_path = model_path
                ml_model_record.scaler_path = scaler_path
                ml_model_record.status = ModelStatus.TRAINED
                ml_model_record.accuracy = metrics["accuracy"]
                ml_model_record.precision = metrics["precision"]
                ml_model_record.recall = metrics["recall"]
                ml_model_record.f1_score = metrics["f1_score"]
                ml_model_record.roc_auc = metrics["roc_auc"]
                ml_model_record.training_duration_seconds = duration
                ml_model_record.feature_importance = feature_imp
                ml_model_record.confusion_matrix = metrics["confusion_matrix"]
                ml_model_record.classification_report = metrics["classification_report"]

                if metrics["f1_score"] > best_f1:
                    best_f1 = metrics["f1_score"]
                    best_model = ml_model_record

                trained_models.append(ml_model_record)
                logger.info(
                    f"Trained {model_type}: F1={metrics['f1_score']:.4f}")

            except Exception as e:
                logger.error(f"Failed to train {model_type}: {e}")
                if ml_model_record:
                    ml_model_record.status = ModelStatus.FAILED
                    ml_model_record.error_message = str(e)

        # Deploy best model
        if best_model:
            self._deploy_model(best_model)

        self.db.commit()

        # Notify
        self._create_training_notification(trained_models)
        return trained_models

    def _train_single_model(
        self, model_type: str,
        X_train, X_test, y_train, y_test
    ) -> Tuple[Any, Dict, Dict]:
        if model_type == "logistic_regression":
            model = LogisticRegression(
                max_iter=1000, random_state=42, class_weight="balanced")
        elif model_type == "random_forest":
            model = RandomForestClassifier(
                n_estimators=100, random_state=42, class_weight="balanced", n_jobs=-1)
        elif model_type == "xgboost":
            model = xgb.XGBClassifier(
                n_estimators=100, max_depth=6, learning_rate=0.1,
                random_state=42, eval_metric="logloss", use_label_encoder=False,
                scale_pos_weight=(y_train == 0).sum() / (y_train == 1).sum(),
            )
        elif model_type == "neural_network":
            return self._train_neural_network(X_train, X_test, y_train, y_test)
        else:
            raise ValueError(f"Unknown model type: {model_type}")

        model.fit(X_train, y_train)
        return model, self._compute_metrics(model, X_test, y_test), self._get_feature_importance(model, model_type)

    def _train_neural_network(self, X_train, X_test, y_train, y_test):
        import tensorflow as tf
        from tensorflow.keras.models import Sequential
        from tensorflow.keras.layers import Dense, Dropout, BatchNormalization
        from tensorflow.keras.callbacks import EarlyStopping

        tf.random.set_seed(42)
        model = Sequential([
            Dense(128, activation="relu", input_shape=(X_train.shape[1],)),
            BatchNormalization(),
            Dropout(0.3),
            Dense(64, activation="relu"),
            BatchNormalization(),
            Dropout(0.2),
            Dense(32, activation="relu"),
            Dropout(0.1),
            Dense(1, activation="sigmoid"),
        ])
        model.compile(optimizer="adam",
                      loss="binary_crossentropy", metrics=["accuracy"])

        early_stop = EarlyStopping(
            monitor="val_loss", patience=10, restore_best_weights=True)
        model.fit(
            X_train, y_train,
            validation_split=0.2,
            epochs=100,
            batch_size=32,
            callbacks=[early_stop],
            verbose=0,
            class_weight={0: 1, 1: (y_train == 0).sum() /
                          max((y_train == 1).sum(), 1)},
        )

        # Wrap TF model for sklearn-compatible interface
        class TFModelWrapper:
            def __init__(self, model):
                self.model = model
                self.model_type = "neural_network"

            def predict(self, X):
                return (self.model.predict(X, verbose=0).flatten() > 0.5).astype(int)

            def predict_proba(self, X):
                probs = self.model.predict(X, verbose=0).flatten()
                return np.column_stack([1 - probs, probs])

        wrapper = TFModelWrapper(model)
        metrics = self._compute_metrics(wrapper, X_test, y_test)
        return wrapper, metrics, {}

    def _compute_metrics(self, model, X_test, y_test) -> Dict:
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1] if hasattr(
            model, "predict_proba") else y_pred

        cm = confusion_matrix(y_test, y_pred).tolist()
        cr = classification_report(y_test, y_pred, output_dict=True)

        return {
            "accuracy": float(accuracy_score(y_test, y_pred)),
            "precision": float(precision_score(y_test, y_pred, zero_division=0)),
            "recall": float(recall_score(y_test, y_pred, zero_division=0)),
            "f1_score": float(f1_score(y_test, y_pred, zero_division=0)),
            "roc_auc": float(roc_auc_score(y_test, y_proba)),
            "confusion_matrix": {"matrix": cm, "labels": ["No Attrition", "Attrition"]},
            "classification_report": cr,
        }

    def _get_feature_importance(self, model, model_type: str) -> Dict:
        if model_type == "logistic_regression":
            importance = np.abs(model.coef_[0])
        elif model_type in ["random_forest", "xgboost"]:
            importance = model.feature_importances_
        else:
            return {}

        return {
            feat: float(imp)
            for feat, imp in sorted(
                zip(FEATURE_COLUMNS, importance),
                key=lambda x: x[1], reverse=True
            )
        }

    def _deploy_model(self, model: MLModel):
        # Archive all deployed models
        self.db.query(MLModel).filter(MLModel.is_deployed == True).update(
            {"is_deployed": False, "is_best": False, "status": ModelStatus.ARCHIVED}
        )
        model.is_deployed = True
        model.is_best = True
        model.status = ModelStatus.DEPLOYED
        self.db.flush()

    def get_deployed_model(self) -> Optional[MLModel]:
        return self.db.query(MLModel).filter(MLModel.is_deployed == True).first()

    def predict_for_employee(self, employee_id: UUID, user_id: Optional[UUID] = None) -> Prediction:
        employee = self.db.query(Employee).filter(
            Employee.id == employee_id).first()
        if not employee:
            from fastapi import HTTPException
            raise HTTPException(404, "Employee not found")

        model_record = self.get_deployed_model()
        if not model_record:
            from fastapi import HTTPException
            raise HTTPException(
                400, "No deployed model. Please train models first.")

        features = self._employee_to_features(employee)
        probability, risk_level = self._run_inference(model_record, features)

        # SHAP-like feature importance
        top_factors = self._get_top_risk_factors(features, probability)

        prediction = Prediction(
            employee_id=employee_id,
            model_id=model_record.id,
            predicted_by_id=user_id,
            attrition_probability=probability,
            predicted_attrition=probability >= 0.5,
            risk_level=risk_level,
            confidence_score=max(probability, 1 - probability),
            input_features=features,
            top_risk_factors=top_factors,
            status=PredictionStatus.COMPLETED,
        )
        self.db.add(prediction)

        # Update employee risk
        employee.risk_score = probability
        employee.risk_level = risk_level

        # Update risk score history
        risk_score_record = RiskScore(
            employee_id=employee_id,
            score=probability,
            level=risk_level,
            factors={"top_factors": top_factors},
            computed_at=datetime.utcnow(),
        )
        self.db.add(risk_score_record)
        self.db.commit()

        # High risk alert notification
        if probability >= 0.75:
            self._create_high_risk_notification(employee, probability)

        return prediction

    def batch_predict(self, employee_ids: Optional[List[UUID]] = None, predict_all: bool = False) -> Dict:
        model_record = self.get_deployed_model()
        if not model_record:
            from fastapi import HTTPException
            raise HTTPException(400, "No deployed model available")

        query = self.db.query(Employee).filter(
            Employee.is_deleted == False,
            Employee.employment_status == EmploymentStatus.ACTIVE,
        )
        if employee_ids:
            query = query.filter(Employee.id.in_(employee_ids))

        employees = query.all()
        batch_id = str(uuid4())
        results = []

        for emp in employees:
            try:
                features = self._employee_to_features(emp)
                probability, risk_level = self._run_inference(
                    model_record, features)
                top_factors = self._get_top_risk_factors(features, probability)

                pred = Prediction(
                    employee_id=emp.id,
                    model_id=model_record.id,
                    attrition_probability=probability,
                    predicted_attrition=probability >= 0.5,
                    risk_level=risk_level,
                    confidence_score=max(probability, 1 - probability),
                    input_features=features,
                    top_risk_factors=top_factors,
                    batch_id=batch_id,
                    is_batch=True,
                    status=PredictionStatus.COMPLETED,
                )
                self.db.add(pred)
                emp.risk_score = probability
                emp.risk_level = risk_level
                results.append({"employee_id": str(
                    emp.id), "probability": probability, "risk_level": risk_level})
            except Exception as e:
                logger.error(f"Batch prediction failed for {emp.id}: {e}")

        self.db.commit()
        return {"batch_id": batch_id, "processed": len(results), "results": results}

    def _employee_to_features(self, emp: Employee) -> Dict:
        from datetime import date
        age = emp.age or 30
        return {
            "age": age,
            "distance_from_home": emp.distance_from_home or 0,
            "job_level": emp.job_level or 1,
            "monthly_income": emp.monthly_income or 3000,
            "num_companies_worked": emp.num_companies_worked or 0,
            "overtime_encoded": 1 if emp.overtime else 0,
            "performance_rating": emp.performance_rating or 3,
            "total_working_years": emp.total_working_years or 0,
            "training_times_last_year": emp.training_times_last_year or 0,
            "years_at_company": emp.years_at_company or 0,
            "years_in_current_role": emp.years_in_current_role or 0,
            "years_since_last_promotion": emp.years_since_last_promotion or 0,
            "years_with_curr_manager": emp.years_with_curr_manager or 0,
            "job_satisfaction": emp.job_satisfaction or 3,
            "environment_satisfaction": emp.environment_satisfaction or 3,
            "relationship_satisfaction": emp.relationship_satisfaction or 3,
            "work_life_balance": emp.work_life_balance or 3,
            "job_involvement": emp.job_involvement or 3,
            "salary_hike_percent": emp.salary_hike_percent or 0,
            "stock_option_level": emp.stock_option_level or 0,
            "num_dependents": emp.num_dependents or 0,
            "remote_work_percent": emp.remote_work_percent or 0,
            "num_projects": emp.num_projects or 0,
            "business_travel_encoded": CATEGORICAL_MAPPINGS["business_travel"].get(
                emp.business_travel or "Non-Travel", 0
            ),
            "education_level_encoded": CATEGORICAL_MAPPINGS["education_level"].get(
                emp.education_level.value if emp.education_level else "bachelor", 3
            ),
        }

    def _run_inference(self, model_record: MLModel, features: Dict) -> Tuple[float, str]:
        with open(model_record.file_path, "rb") as f:
            model = pickle.load(f)
        with open(model_record.scaler_path, "rb") as f:
            scaler = pickle.load(f)

        X = np.array([[features.get(c, 0) for c in FEATURE_COLUMNS]])
        X_scaled = scaler.transform(X)
        probability = float(model.predict_proba(X_scaled)[0][1])

        if probability >= 0.75:
            risk_level = "critical"
        elif probability >= 0.5:
            risk_level = "high"
        elif probability >= 0.25:
            risk_level = "medium"
        else:
            risk_level = "low"

        return probability, risk_level

    def _get_top_risk_factors(self, features: Dict, probability: float) -> List[Dict]:
        risk_weights = {
            "overtime_encoded": {"weight": 0.25, "label": "Overtime Work", "direction": "high"},
            "job_satisfaction": {"weight": -0.20, "label": "Job Satisfaction", "direction": "low"},
            "work_life_balance": {"weight": -0.18, "label": "Work-Life Balance", "direction": "low"},
            "years_at_company": {"weight": -0.10, "label": "Tenure", "direction": "low"},
            "distance_from_home": {"weight": 0.08, "label": "Distance from Home", "direction": "high"},
            "job_involvement": {"weight": -0.12, "label": "Job Involvement", "direction": "low"},
            "environment_satisfaction": {"weight": -0.15, "label": "Environment Satisfaction", "direction": "low"},
            "salary_hike_percent": {"weight": -0.06, "label": "Salary Growth", "direction": "low"},
            "num_companies_worked": {"weight": 0.07, "label": "Career Hops", "direction": "high"},
        }

        factors = []
        for feat, config in risk_weights.items():
            val = features.get(feat, 0)
            impact = abs(val * config["weight"])
            factors.append({
                "feature": feat,
                "label": config["label"],
                "value": val,
                "impact": round(impact, 4),
                "direction": config["direction"],
            })

        return sorted(factors, key=lambda x: x["impact"], reverse=True)[:5]

    def _get_model_name(self, model_type: str) -> str:
        return {
            "logistic_regression": "Logistic Regression",
            "random_forest": "Random Forest",
            "xgboost": "XGBoost",
            "neural_network": "Neural Network",
        }.get(model_type, model_type)

    def _create_training_notification(self, models: List[MLModel]):
        best = max(models, key=lambda m: m.f1_score or 0, default=None)
        if not best:
            return
        notif = Notification(
            type=NotificationType.MODEL_TRAINED,
            title="ML Model Training Complete",
            message=f"Training complete. Best model: {best.name} with F1={best.f1_score:.3f}",
            data={"model_id": str(best.id), "model_type": best.model_type},
        )
        self.db.add(notif)
        self.db.flush()

    def _create_high_risk_notification(self, employee: Employee, probability: float):
        notif = Notification(
            type=NotificationType.HIGH_RISK_ALERT,
            title=f"High Attrition Risk: {employee.full_name}",
            message=f"Employee {employee.full_name} has a {probability:.1%} attrition probability",
            data={"employee_id": str(employee.id), "probability": probability},
        )
        self.db.add(notif)
        self.db.flush()

    def get_model_comparison(self) -> List[Dict]:
        models = self.db.query(MLModel).filter(
            MLModel.status.in_(
                [ModelStatus.TRAINED, ModelStatus.DEPLOYED, ModelStatus.ARCHIVED])
        ).order_by(MLModel.created_at.desc()).limit(20).all()
        return [
            {
                "id": str(m.id),
                "name": m.name,
                "model_type": m.model_type,
                "accuracy": m.accuracy,
                "precision": m.precision,
                "recall": m.recall,
                "f1_score": m.f1_score,
                "roc_auc": m.roc_auc,
                "is_deployed": m.is_deployed,
                "is_best": m.is_best,
                "created_at": m.created_at.isoformat(),
            }
            for m in models
        ]

    def deploy_model(self, model_id: UUID) -> MLModel:
        model = self.db.query(MLModel).filter(MLModel.id == model_id).first()
        if not model:
            from fastapi import HTTPException
            raise HTTPException(404, "Model not found")
        if model.status not in [ModelStatus.TRAINED, ModelStatus.ARCHIVED]:
            from fastapi import HTTPException
            raise HTTPException(
                400, f"Cannot deploy model with status: {model.status}")
        self._deploy_model(model)
        self.db.commit()
        return model
