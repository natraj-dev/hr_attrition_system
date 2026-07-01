from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional, List
from uuid import UUID
import io

from app.db.session import get_db
from app.services.employee_service import EmployeeService
from app.schemas.employee import (
    EmployeeCreate, EmployeeUpdate, EmployeeResponse,
    EmployeeListResponse, EmployeeFilter, EmployeeStats,
)
from app.schemas.schemas import PaginatedResponse, MessageResponse
from app.core.dependencies import (
    get_current_active_user, require_hr, require_any, log_audit
)
from app.models.user import User

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.get("", response_model=dict)
def list_employees(
    search: Optional[str] = None,
    department_id: Optional[UUID] = None,
    employment_status: Optional[str] = None,
    job_role: Optional[str] = None,
    min_income: Optional[float] = None,
    max_income: Optional[float] = None,
    attrition: Optional[bool] = None,
    risk_level: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = "created_at",
    sort_desc: bool = True,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    filters = EmployeeFilter(
        search=search, department_id=department_id,
        employment_status=employment_status, job_role=job_role,
        min_income=min_income, max_income=max_income,
        attrition=attrition, risk_level=risk_level,
    )
    service = EmployeeService(db)
    result = service.list_employees(filters, page, page_size, sort_by, sort_desc)
    result["items"] = [
        {**EmployeeListResponse.model_validate(e).model_dump(),
         "department_name": e.department.name if e.department else None}
        for e in result["items"]
    ]
    return result


@router.post("", response_model=EmployeeResponse, status_code=201)
def create_employee(
    data: EmployeeCreate,
    request: Request,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    service = EmployeeService(db)
    emp = service.create_employee(data)
    log_audit(db, current_user.id, "EMPLOYEE_CREATED", "employee", str(emp.id),
              f"Created employee {emp.employee_id}", request=request)
    resp = EmployeeResponse.model_validate(emp)
    resp.department_name = emp.department.name if emp.department else None
    return resp


@router.get("/stats", response_model=EmployeeStats)
def get_stats(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    return EmployeeService(db).get_employee_stats()


@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: UUID,
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    emp = EmployeeService(db).get_employee(employee_id)
    resp = EmployeeResponse.model_validate(emp)
    resp.department_name = emp.department.name if emp.department else None
    return resp


@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: UUID,
    data: EmployeeUpdate,
    request: Request,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    service = EmployeeService(db)
    emp = service.update_employee(employee_id, data)
    log_audit(db, current_user.id, "EMPLOYEE_UPDATED", "employee", str(employee_id), request=request)
    resp = EmployeeResponse.model_validate(emp)
    resp.department_name = emp.department.name if emp.department else None
    return resp


@router.delete("/{employee_id}", response_model=MessageResponse)
def delete_employee(
    employee_id: UUID,
    request: Request,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    EmployeeService(db).delete_employee(employee_id)
    log_audit(db, current_user.id, "EMPLOYEE_DELETED", "employee", str(employee_id), request=request)
    return MessageResponse(message="Employee deleted successfully")


@router.post("/{employee_id}/mark-attrition", response_model=EmployeeResponse)
def mark_attrition(
    employee_id: UUID,
    reason: Optional[str] = None,
    request: Request = None,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    emp = EmployeeService(db).mark_attrition(employee_id, reason)
    log_audit(db, current_user.id, "EMPLOYEE_ATTRITION", "employee", str(employee_id), request=request)
    resp = EmployeeResponse.model_validate(emp)
    resp.department_name = emp.department.name if emp.department else None
    return resp


@router.post("/upload/csv", response_model=MessageResponse)
async def upload_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    import pandas as pd
    if not file.filename.endswith((".csv", ".xlsx", ".xls")):
        raise HTTPException(400, "Only CSV and Excel files are supported")

    content = await file.read()
    try:
        if file.filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(400, f"Failed to parse file: {e}")

    result = EmployeeService(db).bulk_import_from_df(df)
    return MessageResponse(
        message=f"Import complete: {result['imported']} imported, {len(result['errors'])} errors",
        data=result,
    )


@router.get("/export/csv")
def export_csv(
    current_user: User = Depends(require_any),
    db: Session = Depends(get_db),
):
    import csv, io
    from app.models.employee import Employee

    employees = db.query(Employee).filter(Employee.is_deleted == False).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "employee_id", "full_name", "email", "department", "job_role", "job_level",
        "monthly_income", "years_at_company", "employment_status", "attrition",
        "risk_score", "risk_level", "job_satisfaction", "performance_rating",
    ])
    for emp in employees:
        writer.writerow([
            emp.employee_id, emp.full_name, emp.email,
            emp.department.name if emp.department else "",
            emp.job_role, emp.job_level, emp.monthly_income,
            round(emp.years_at_company, 2), emp.employment_status.value,
            emp.attrition, round(emp.risk_score or 0, 4), emp.risk_level,
            emp.job_satisfaction, emp.performance_rating,
        ])

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=employees.csv"},
    )
