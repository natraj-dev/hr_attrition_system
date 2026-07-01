from fastapi import APIRouter, Depends, HTTPException, Query, Request, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.db.session import get_db
from app.schemas.schemas import (
    DepartmentCreate, DepartmentUpdate, DepartmentResponse,
    NotificationResponse, ReportCreateRequest, ReportResponse,
    AIRecommendationRequest, AIRecommendationResponse, AnalyticsDashboard,
    AuditLogResponse, MessageResponse,
)
from app.core.dependencies import (
    get_current_active_user, require_hr, require_admin,
    require_any, require_hr_manager, log_audit,
)
from app.models.user import User, UserRole
from app.models.department import Department
from app.models.employee import Employee, EmploymentStatus
from app.models.prediction import Prediction, MLModel
from app.models.notification import Notification, Report, AuditLog, SecurityLog, ReportType, ReportFormat
from app.services.notification_service import NotificationService
from app.services.report_service import ReportService

# ─── Departments ──────────────────────────────────────────────────────────────

departments_router = APIRouter(prefix="/departments", tags=["Departments"])


@departments_router.get("", response_model=List[DepartmentResponse])
def list_departments(
    db: Session = Depends(get_db),
):
    return (
        db.query(Department)
        .filter(Department.is_deleted == False)
        .order_by(Department.name)
        .all()
    )


@departments_router.post("", response_model=DepartmentResponse, status_code=201)
def create_department(
    data: DepartmentCreate,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if db.query(Department).filter(Department.name == data.name).first():
        raise HTTPException(400, "Department name already exists")
    dept = Department(**data.model_dump())
    db.add(dept)
    db.commit()
    db.refresh(dept)
    log_audit(db, current_user.id, "DEPT_CREATED",
              "department", str(dept.id), request=request)
    return dept


@departments_router.get("/{dept_id}", response_model=DepartmentResponse)
def get_department(
    dept_id: UUID,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    dept = db.query(Department).filter(Department.id == dept_id).first()
    if not dept:
        raise HTTPException(404, "Department not found")
    return dept


@departments_router.put("/{dept_id}", response_model=DepartmentResponse)
def update_department(
    dept_id: UUID,
    data: DepartmentUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    dept = db.query(Department).filter(Department.id == dept_id).first()
    if not dept:
        raise HTTPException(404, "Department not found")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(dept, field, value)
    db.commit()
    db.refresh(dept)
    return dept


@departments_router.delete("/{dept_id}")
def delete_department(
    dept_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    dept = db.query(Department).filter(Department.id == dept_id).first()
    if not dept:
        raise HTTPException(404, "Department not found")
    emp_count = db.query(func.count(Employee.id)).filter(
        Employee.department_id == dept_id, Employee.is_deleted == False
    ).scalar()
    if emp_count > 0:
        raise HTTPException(
            400, f"Cannot delete department with {emp_count} active employees")
    dept.is_deleted = True
    dept.deleted_at = datetime.utcnow()
    db.commit()
    return {"message": "Department deleted"}


@departments_router.get("/{dept_id}/analytics")
def department_analytics(
    dept_id: UUID,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    dept = db.query(Department).filter(Department.id == dept_id).first()
    if not dept:
        raise HTTPException(404, "Department not found")

    employees = db.query(Employee).filter(
        Employee.department_id == dept_id, Employee.is_deleted == False
    ).all()

    total = len(employees)
    active = sum(1 for e in employees if e.employment_status ==
                 EmploymentStatus.ACTIVE)
    attrited = sum(1 for e in employees if e.attrition)
    high_risk = sum(1 for e in employees if e.risk_level in [
                    "high", "critical"])

    return {
        "department": DepartmentResponse.model_validate(dept).model_dump(),
        "total_employees": total,
        "active_employees": active,
        "attrition_count": attrited,
        "attrition_rate": round((attrited / total * 100) if total > 0 else 0, 2),
        "high_risk_count": high_risk,
        "avg_satisfaction": round(sum(e.job_satisfaction for e in employees) / total, 2) if total > 0 else 0,
        "avg_performance": round(sum(e.performance_rating for e in employees) / total, 2) if total > 0 else 0,
        "avg_income": round(sum(e.monthly_income for e in employees) / total, 2) if total > 0 else 0,
        "overtime_count": sum(1 for e in employees if e.overtime),
    }


# ─── Analytics Dashboard ──────────────────────────────────────────────────────

analytics_router = APIRouter(prefix="/analytics", tags=["Analytics"])


@analytics_router.get("/dashboard")
def analytics_dashboard(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    total = db.query(func.count(Employee.id)).filter(
        Employee.is_deleted == False).scalar()
    active = db.query(func.count(Employee.id)).filter(
        Employee.is_deleted == False, Employee.employment_status == EmploymentStatus.ACTIVE
    ).scalar()
    attrition_count = db.query(func.count(Employee.id)).filter(
        Employee.is_deleted == False, Employee.attrition == True
    ).scalar()
    high_risk = db.query(func.count(Employee.id)).filter(
        Employee.is_deleted == False, Employee.risk_level.in_(
            ["high", "critical"])
    ).scalar()
    medium_risk = db.query(func.count(Employee.id)).filter(
        Employee.is_deleted == False, Employee.risk_level == "medium"
    ).scalar()
    low_risk = db.query(func.count(Employee.id)).filter(
        Employee.is_deleted == False, Employee.risk_level == "low"
    ).scalar()

    avg_risk = db.query(func.avg(Employee.risk_score)).filter(
        Employee.is_deleted == False, Employee.risk_score != None
    ).scalar() or 0

    deployed = db.query(MLModel).filter(MLModel.is_deployed == True).first()
    total_predictions = db.query(func.count(Prediction.id)).scalar()

    # Department risk breakdown
    dept_results = db.query(
        Department.name, Department.attrition_rate, Department.risk_score,
        Department.employee_count, Department.avg_satisfaction,
    ).filter(Department.is_active == True).all()

    dept_breakdown = [
        {"name": r.name, "attrition_rate": r.attrition_rate, "risk_score": r.risk_score,
         "employee_count": r.employee_count, "avg_satisfaction": r.avg_satisfaction}
        for r in dept_results
    ]

    # Satisfaction overview
    avg_sat_results = db.query(
        func.avg(Employee.job_satisfaction).label("job"),
        func.avg(Employee.environment_satisfaction).label("env"),
        func.avg(Employee.relationship_satisfaction).label("rel"),
        func.avg(Employee.work_life_balance).label("wlb"),
        func.avg(Employee.job_involvement).label("inv"),
    ).filter(Employee.is_deleted == False).first()

    sat_overview = {
        "job_satisfaction": round(float(avg_sat_results.job or 0), 2),
        "environment_satisfaction": round(float(avg_sat_results.env or 0), 2),
        "relationship_satisfaction": round(float(avg_sat_results.rel or 0), 2),
        "work_life_balance": round(float(avg_sat_results.wlb or 0), 2),
        "job_involvement": round(float(avg_sat_results.inv or 0), 2),
    }

    # Recent predictions
    recent_preds = db.query(Prediction).order_by(
        desc(Prediction.created_at)
    ).limit(5).all()

    return {
        "total_employees": total,
        "active_employees": active,
        "attrition_count": attrition_count,
        "attrition_rate": round((attrition_count / total * 100) if total > 0 else 0, 2),
        "avg_risk_score": round(float(avg_risk), 4),
        "high_risk_employees": high_risk,
        "medium_risk_employees": medium_risk,
        "low_risk_employees": low_risk,
        "total_predictions": total_predictions,
        "model_accuracy": deployed.accuracy if deployed else None,
        "model_name": deployed.name if deployed else None,
        "dept_risk_breakdown": dept_breakdown,
        "satisfaction_overview": sat_overview,
        "risk_distribution": {"high": high_risk, "medium": medium_risk, "low": low_risk},
        "recent_predictions": [
            {
                "id": str(p.id), "employee_id": str(p.employee_id),
                "probability": p.attrition_probability, "risk_level": p.risk_level,
                "created_at": p.created_at.isoformat(),
            }
            for p in recent_preds
        ],
    }


@analytics_router.get("/attrition-trends")
def attrition_trends(
    months: int = 12,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    from datetime import timedelta
    import calendar
    now = datetime.utcnow()
    trend = []
    for i in range(months - 1, -1, -1):
        month_date = datetime(now.year, now.month, 1) - timedelta(days=i * 30)
        month_start = datetime(month_date.year, month_date.month, 1)
        last_day = calendar.monthrange(month_date.year, month_date.month)[1]
        month_end = datetime(
            month_date.year, month_date.month, last_day, 23, 59, 59)

        count = db.query(func.count(Employee.id)).filter(
            Employee.is_deleted == False,
            Employee.attrition_date >= month_start.date(),
            Employee.attrition_date <= month_end.date(),
        ).scalar()

        total = db.query(func.count(Employee.id)).filter(
            Employee.is_deleted == False,
            Employee.hire_date <= month_end.date(),
        ).scalar()

        trend.append({
            "month": month_start.strftime("%Y-%m"),
            "label": month_start.strftime("%b %Y"),
            "attrition_count": count,
            "total_employees": total,
            "attrition_rate": round((count / total * 100) if total > 0 else 0, 2),
        })
    return trend


@analytics_router.get("/satisfaction-heatmap")
def satisfaction_heatmap(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    depts = db.query(Department).filter(Department.is_active == True).all()
    result = []
    metrics = ["job_satisfaction", "environment_satisfaction", "relationship_satisfaction",
               "work_life_balance", "job_involvement"]
    for dept in depts:
        row = {"department": dept.name}
        for metric in metrics:
            avg = db.query(func.avg(getattr(Employee, metric))).filter(
                Employee.department_id == dept.id, Employee.is_deleted == False
            ).scalar()
            row[metric] = round(float(avg or 0), 2)
        result.append(row)
    return result


@analytics_router.get("/risk-heatmap")
def risk_heatmap(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    employees = db.query(
        Employee.job_role, Employee.risk_level, func.count(
            Employee.id).label("count"),
        func.avg(Employee.risk_score).label("avg_risk"),
    ).filter(
        Employee.is_deleted == False, Employee.risk_level != None
    ).group_by(Employee.job_role, Employee.risk_level).all()

    return [
        {"role": r.job_role, "risk_level": r.risk_level,
         "count": r.count, "avg_risk": round(float(r.avg_risk or 0), 3)}
        for r in employees
    ]


# ─── Notifications ─────────────────────────────────────────────────────────────

notifications_router = APIRouter(
    prefix="/notifications", tags=["Notifications"])


@notifications_router.get("", response_model=dict)
def get_notifications(
    unread_only: bool = False,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    result = NotificationService(db).get_user_notifications(
        current_user.id, unread_only, page, page_size
    )
    result["items"] = [NotificationResponse.model_validate(
        n).model_dump() for n in result["items"]]
    return result


@notifications_router.post("/{notification_id}/read")
def mark_read(
    notification_id: UUID,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    NotificationService(db).mark_read(notification_id, current_user.id)
    return {"message": "Marked as read"}


@notifications_router.post("/read-all")
def mark_all_read(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    NotificationService(db).mark_all_read(current_user.id)
    return {"message": "All notifications marked as read"}


@notifications_router.delete("/{notification_id}")
def delete_notification(
    notification_id: UUID,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    NotificationService(db).delete_notification(
        notification_id, current_user.id)
    return {"message": "Notification deleted"}


# ─── Reports ───────────────────────────────────────────────────────────────────

reports_router = APIRouter(prefix="/reports", tags=["Reports"])


@reports_router.post("", response_model=ReportResponse, status_code=201)
def create_report(
    data: ReportCreateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    report = Report(
        name=data.name,
        description=data.description,
        report_type=data.report_type,
        format=data.format,
        parameters=data.parameters,
        is_scheduled=data.is_scheduled,
        schedule_cron=data.schedule_cron,
        generated_by_id=current_user.id,
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    background_tasks.add_task(
        _generate_report_bg, str(report.id), db.get_bind().url)
    return report


def _generate_report_bg(report_id: str, db_url):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from uuid import UUID
    engine = create_engine(str(db_url))
    db = sessionmaker(bind=engine)()
    try:
        ReportService(db).generate_report(UUID(report_id))
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Report generation error: {e}")
    finally:
        db.close()


@reports_router.get("", response_model=List[ReportResponse])
def list_reports(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    return db.query(Report).order_by(desc(Report.created_at)).all()


@reports_router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: UUID,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(404, "Report not found")
    return report


@reports_router.get("/{report_id}/download")
def download_report(
    report_id: UUID,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(404, "Report not found")
    if report.status != "ready":
        raise HTTPException(400, f"Report not ready. Status: {report.status}")
    if not report.file_path:
        raise HTTPException(404, "Report file not found")

    ext = {"pdf": "application/pdf", "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
           "csv": "text/csv"}.get(report.format.value, "application/octet-stream")
    filename = f"{report.name.replace(' ', '_')}.{report.format.value}"
    return FileResponse(report.file_path, media_type=ext, filename=filename)


@reports_router.delete("/{report_id}")
def delete_report(
    report_id: UUID,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(404, "Report not found")
    db.delete(report)
    db.commit()
    return {"message": "Report deleted"}


# ─── AI Recommendations ───────────────────────────────────────────────────────

ai_router = APIRouter(prefix="/ai", tags=["AI Recommendations"])


@ai_router.post("/recommend", response_model=AIRecommendationResponse)
async def get_recommendation(
    request: AIRecommendationRequest,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    from app.services.ai_service import AIRecommendationService
    service = AIRecommendationService(db)
    content = await service.generate_recommendation(
        request.recommendation_type,
        request.employee_id,
        request.department_id,
        request.context,
    )
    return AIRecommendationResponse(
        recommendation_type=request.recommendation_type,
        content=content,
        generated_at=datetime.utcnow(),
        employee_id=request.employee_id,
        department_id=request.department_id,
    )


@ai_router.get("/hr-summary")
async def hr_summary(
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    from app.services.ai_service import AIRecommendationService
    content = await AIRecommendationService(db).generate_hr_summary()
    return {"summary": content, "generated_at": datetime.utcnow().isoformat()}


# ─── Admin & Users ────────────────────────────────────────────────────────────

admin_router = APIRouter(prefix="/admin", tags=["Admin"])


@admin_router.get("/users")
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    role: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from sqlalchemy import or_
    query = db.query(User).filter(User.is_deleted == False)
    if role:
        query = query.filter(User.role == role)
    if search:
        s = f"%{search}%"
        query = query.filter(or_(User.email.ilike(
            s), User.full_name.ilike(s), User.username.ilike(s)))
    total = query.count()
    users = query.order_by(desc(User.created_at)).offset(
        (page - 1) * page_size).limit(page_size).all()
    from app.schemas.user import UserListResponse
    return {
        "items": [UserListResponse.model_validate(u).model_dump() for u in users],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@admin_router.put("/users/{user_id}")
def update_user(
    user_id: UUID,
    data: dict,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    allowed = ["role", "is_active", "is_verified",
               "full_name", "department_id"]
    for k, v in data.items():
        if k in allowed:
            if k == "role":
                v = UserRole(v)
            setattr(user, k, v)
    db.commit()
    from app.schemas.user import UserResponse
    return UserResponse.model_validate(user)


@admin_router.delete("/users/{user_id}")
def delete_user(
    user_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if user_id == current_user.id:
        raise HTTPException(400, "Cannot delete your own account")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    user.is_deleted = True
    user.deleted_at = datetime.utcnow()
    db.commit()
    return {"message": "User deleted"}


@admin_router.get("/audit-logs")
def audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    action: Optional[str] = None,
    user_id: Optional[UUID] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action}%"))
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    total = query.count()
    logs = query.order_by(desc(AuditLog.created_at)).offset(
        (page - 1) * page_size).limit(page_size).all()
    return {
        "items": [AuditLogResponse.model_validate(l).model_dump() for l in logs],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@admin_router.get("/security-logs")
def security_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    threats_only: bool = False,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(SecurityLog)
    if threats_only:
        query = query.filter(SecurityLog.is_threat == True)
    total = query.count()
    logs = query.order_by(desc(SecurityLog.created_at)).offset(
        (page - 1) * page_size).limit(page_size).all()
    return {
        "items": [
            {
                "id": str(l.id), "event_type": l.event_type, "ip_address": l.ip_address,
                "severity": l.severity, "is_threat": l.is_threat,
                "description": l.description, "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@admin_router.get("/system-stats")
def system_stats(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return {
        "total_users": db.query(func.count(User.id)).filter(User.is_deleted == False).scalar(),
        "total_employees": db.query(func.count(Employee.id)).filter(Employee.is_deleted == False).scalar(),
        "total_departments": db.query(func.count(Department.id)).filter(Department.is_deleted == False).scalar(),
        "total_predictions": db.query(func.count(Prediction.id)).scalar(),
        "total_models": db.query(func.count(MLModel.id)).scalar(),
        "total_reports": db.query(func.count(Report.id)).scalar(),
        "unread_notifications": db.query(func.count(Notification.id)).filter(
            Notification.is_read == False, Notification.is_deleted == False
        ).scalar(),
    }
