"""
Background tasks for scheduled jobs:
- Auto-retraining
- Risk score updates
- Report generation
- Notification cleanup
"""
import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def update_risk_scores_task(db: Session):
    """Recalculate risk scores for all active employees."""
    from app.models.employee import Employee, EmploymentStatus
    from app.ml.ml_service import MLService
    try:
        service = MLService(db)
        model = service.get_deployed_model()
        if not model:
            logger.warning("No deployed model for risk score update")
            return

        employees = db.query(Employee).filter(
            Employee.is_deleted == False,
            Employee.employment_status == EmploymentStatus.ACTIVE,
        ).all()

        updated = 0
        for emp in employees:
            try:
                features = service._employee_to_features(emp)
                prob, level = service._run_inference(model, features)
                emp.risk_score = prob
                emp.risk_level = level
                updated += 1
            except Exception as e:
                logger.error(f"Risk update failed for {emp.id}: {e}")

        db.commit()
        logger.info(f"Risk scores updated for {updated} employees")
    except Exception as e:
        logger.error(f"Risk score update task failed: {e}")
        db.rollback()


def cleanup_expired_tokens_task(db: Session):
    """Remove expired sessions and tokens."""
    from app.models.user import UserSession
    try:
        expired = db.query(UserSession).filter(
            UserSession.expires_at < datetime.utcnow()
        ).delete()
        db.commit()
        logger.info(f"Cleaned up {expired} expired sessions")
    except Exception as e:
        logger.error(f"Token cleanup failed: {e}")
        db.rollback()


def cleanup_old_notifications_task(db: Session):
    """Remove read notifications older than 30 days."""
    from app.models.notification import Notification
    try:
        cutoff = datetime.utcnow() - timedelta(days=30)
        deleted = db.query(Notification).filter(
            Notification.is_read == True,
            Notification.created_at < cutoff,
        ).delete()
        db.commit()
        logger.info(f"Cleaned up {deleted} old notifications")
    except Exception as e:
        logger.error(f"Notification cleanup failed: {e}")
        db.rollback()


def update_department_stats_task(db: Session):
    """Recalculate all department statistics."""
    from app.models.department import Department
    from app.models.employee import Employee, EmploymentStatus
    from sqlalchemy import func
    try:
        departments = db.query(Department).filter(Department.is_active == True).all()
        for dept in departments:
            total = db.query(func.count(Employee.id)).filter(
                Employee.department_id == dept.id,
                Employee.is_deleted == False,
            ).scalar()
            active = db.query(func.count(Employee.id)).filter(
                Employee.department_id == dept.id,
                Employee.is_deleted == False,
                Employee.employment_status == EmploymentStatus.ACTIVE,
            ).scalar()
            attrition_count = db.query(func.count(Employee.id)).filter(
                Employee.department_id == dept.id,
                Employee.is_deleted == False,
                Employee.attrition == True,
            ).scalar()
            avg_sat = db.query(func.avg(Employee.job_satisfaction)).filter(
                Employee.department_id == dept.id,
                Employee.is_deleted == False,
            ).scalar() or 0

            dept.employee_count = active
            dept.attrition_rate = round((attrition_count / total * 100) if total > 0 else 0, 2)
            dept.avg_satisfaction = round(float(avg_sat), 2)

        db.commit()
        logger.info(f"Department stats updated for {len(departments)} departments")
    except Exception as e:
        logger.error(f"Department stats update failed: {e}")
        db.rollback()
