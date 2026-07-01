from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_, or_, desc
from fastapi import HTTPException
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import date, datetime
import logging

from app.models.employee import Employee, EmploymentStatus
from app.models.department import Department
from app.schemas.employee import EmployeeCreate, EmployeeUpdate, EmployeeFilter, EmployeeStats

logger = logging.getLogger(__name__)


class EmployeeService:
    def __init__(self, db: Session):
        self.db = db

    def create_employee(self, data: EmployeeCreate) -> Employee:
        if self.db.query(Employee).filter(Employee.employee_id == data.employee_id).first():
            raise HTTPException(400, detail=f"Employee ID '{data.employee_id}' already exists")
        if self.db.query(Employee).filter(Employee.email == data.email).first():
            raise HTTPException(400, detail=f"Employee email '{data.email}' already registered")

        dept = self.db.query(Department).filter(Department.id == data.department_id).first()
        if not dept:
            raise HTTPException(404, detail="Department not found")

        employee = Employee(**data.model_dump())
        employee.years_at_company = (date.today() - data.hire_date).days / 365.25
        self.db.add(employee)
        self.db.flush()

        # Update department count
        self._update_department_stats(data.department_id)
        self.db.commit()
        self.db.refresh(employee)
        return employee

    def get_employee(self, employee_id: UUID) -> Employee:
        emp = self.db.query(Employee).options(
            joinedload(Employee.department)
        ).filter(
            Employee.id == employee_id,
            Employee.is_deleted == False,
        ).first()
        if not emp:
            raise HTTPException(404, detail="Employee not found")
        return emp

    def get_employee_by_emp_id(self, employee_id: str) -> Employee:
        emp = self.db.query(Employee).filter(
            Employee.employee_id == employee_id,
            Employee.is_deleted == False,
        ).first()
        if not emp:
            raise HTTPException(404, detail="Employee not found")
        return emp

    def list_employees(
        self,
        filters: Optional[EmployeeFilter] = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "created_at",
        sort_desc: bool = True,
    ) -> Dict[str, Any]:
        query = self.db.query(Employee).options(
            joinedload(Employee.department)
        ).filter(Employee.is_deleted == False)

        if filters:
            if filters.department_id:
                query = query.filter(Employee.department_id == filters.department_id)
            if filters.employment_status:
                query = query.filter(Employee.employment_status == filters.employment_status)
            if filters.job_role:
                query = query.filter(Employee.job_role.ilike(f"%{filters.job_role}%"))
            if filters.min_income is not None:
                query = query.filter(Employee.monthly_income >= filters.min_income)
            if filters.max_income is not None:
                query = query.filter(Employee.monthly_income <= filters.max_income)
            if filters.attrition is not None:
                query = query.filter(Employee.attrition == filters.attrition)
            if filters.risk_level:
                query = query.filter(Employee.risk_level == filters.risk_level)
            if filters.search:
                search = f"%{filters.search}%"
                query = query.filter(
                    or_(
                        Employee.first_name.ilike(search),
                        Employee.last_name.ilike(search),
                        Employee.email.ilike(search),
                        Employee.employee_id.ilike(search),
                        Employee.job_role.ilike(search),
                    )
                )

        total = query.count()

        # Sorting
        sort_col = getattr(Employee, sort_by, Employee.created_at)
        if sort_desc:
            query = query.order_by(desc(sort_col))
        else:
            query = query.order_by(sort_col)

        offset = (page - 1) * page_size
        employees = query.offset(offset).limit(page_size).all()

        return {
            "items": employees,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
        }

    def update_employee(self, employee_id: UUID, data: EmployeeUpdate) -> Employee:
        emp = self.get_employee(employee_id)
        old_dept = emp.department_id

        update_data = data.model_dump(exclude_none=True)
        for field, value in update_data.items():
            setattr(emp, field, value)

        emp.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(emp)

        # Update department stats if department changed
        if "department_id" in update_data and update_data["department_id"] != old_dept:
            self._update_department_stats(old_dept)
            self._update_department_stats(emp.department_id)

        return emp

    def delete_employee(self, employee_id: UUID):
        emp = self.get_employee(employee_id)
        emp.is_deleted = True
        emp.deleted_at = datetime.utcnow()
        self.db.commit()
        self._update_department_stats(emp.department_id)

    def mark_attrition(self, employee_id: UUID, termination_reason: Optional[str] = None):
        emp = self.get_employee(employee_id)
        emp.attrition = True
        emp.attrition_date = date.today()
        emp.employment_status = EmploymentStatus.RESIGNED
        emp.termination_date = date.today()
        emp.termination_reason = termination_reason
        self.db.commit()
        self._update_department_stats(emp.department_id)
        return emp

    def get_employee_stats(self) -> Dict[str, Any]:
        total = self.db.query(func.count(Employee.id)).filter(Employee.is_deleted == False).scalar()
        active = self.db.query(func.count(Employee.id)).filter(
            Employee.is_deleted == False,
            Employee.employment_status == EmploymentStatus.ACTIVE
        ).scalar()
        attrition_count = self.db.query(func.count(Employee.id)).filter(
            Employee.is_deleted == False,
            Employee.attrition == True
        ).scalar()
        attrition_rate = (attrition_count / total * 100) if total > 0 else 0

        avg_satisfaction = self.db.query(
            func.avg(Employee.job_satisfaction)
        ).filter(Employee.is_deleted == False).scalar() or 0

        avg_performance = self.db.query(
            func.avg(Employee.performance_rating)
        ).filter(Employee.is_deleted == False).scalar() or 0

        avg_income = self.db.query(
            func.avg(Employee.monthly_income)
        ).filter(Employee.is_deleted == False).scalar() or 0

        high_risk = self.db.query(func.count(Employee.id)).filter(
            Employee.is_deleted == False,
            Employee.risk_level == "high"
        ).scalar()
        medium_risk = self.db.query(func.count(Employee.id)).filter(
            Employee.is_deleted == False,
            Employee.risk_level == "medium"
        ).scalar()
        low_risk = self.db.query(func.count(Employee.id)).filter(
            Employee.is_deleted == False,
            Employee.risk_level == "low"
        ).scalar()

        # Department breakdown
        dept_results = self.db.query(
            Department.name,
            func.count(Employee.id).label("count"),
            func.avg(Employee.job_satisfaction).label("avg_sat"),
            func.sum(func.cast(Employee.attrition, func.Integer())).label("attrition")
        ).join(Department, Employee.department_id == Department.id).filter(
            Employee.is_deleted == False
        ).group_by(Department.name).all()

        dept_breakdown = [
            {
                "name": r.name, "count": r.count,
                "avg_satisfaction": round(float(r.avg_sat or 0), 2),
                "attrition_count": r.attrition or 0
            }
            for r in dept_results
        ]

        return {
            "total_employees": total,
            "active_employees": active,
            "attrition_count": attrition_count,
            "attrition_rate": round(attrition_rate, 2),
            "avg_satisfaction": round(float(avg_satisfaction), 2),
            "avg_performance": round(float(avg_performance), 2),
            "avg_income": round(float(avg_income), 2),
            "high_risk_count": high_risk,
            "medium_risk_count": medium_risk,
            "low_risk_count": low_risk,
            "dept_breakdown": dept_breakdown,
            "role_breakdown": self._get_role_breakdown(),
            "tenure_breakdown": self._get_tenure_breakdown(),
        }

    def _get_role_breakdown(self):
        results = self.db.query(
            Employee.job_role,
            func.count(Employee.id).label("count")
        ).filter(Employee.is_deleted == False).group_by(Employee.job_role).order_by(
            desc("count")
        ).limit(10).all()
        return [{"role": r.job_role, "count": r.count} for r in results]

    def _get_tenure_breakdown(self):
        employees = self.db.query(Employee.years_at_company).filter(
            Employee.is_deleted == False
        ).all()
        brackets = {"0-1": 0, "1-3": 0, "3-5": 0, "5-10": 0, "10+": 0}
        for (years,) in employees:
            if years < 1:
                brackets["0-1"] += 1
            elif years < 3:
                brackets["1-3"] += 1
            elif years < 5:
                brackets["3-5"] += 1
            elif years < 10:
                brackets["5-10"] += 1
            else:
                brackets["10+"] += 1
        return [{"range": k, "count": v} for k, v in brackets.items()]

    def _update_department_stats(self, department_id):
        if not department_id:
            return
        dept = self.db.query(Department).filter(Department.id == department_id).first()
        if not dept:
            return
        count = self.db.query(func.count(Employee.id)).filter(
            Employee.department_id == department_id,
            Employee.is_deleted == False,
            Employee.employment_status == EmploymentStatus.ACTIVE,
        ).scalar()
        total = self.db.query(func.count(Employee.id)).filter(
            Employee.department_id == department_id,
            Employee.is_deleted == False,
        ).scalar()
        attrition_count = self.db.query(func.count(Employee.id)).filter(
            Employee.department_id == department_id,
            Employee.is_deleted == False,
            Employee.attrition == True,
        ).scalar()
        avg_sat = self.db.query(func.avg(Employee.job_satisfaction)).filter(
            Employee.department_id == department_id,
            Employee.is_deleted == False,
        ).scalar() or 0

        dept.employee_count = count
        dept.attrition_rate = (attrition_count / total * 100) if total > 0 else 0
        dept.avg_satisfaction = round(float(avg_sat), 2)
        self.db.flush()

    def bulk_import_from_df(self, df) -> Dict[str, Any]:
        """Import employees from a pandas DataFrame."""
        imported = 0
        errors = []
        for _, row in df.iterrows():
            try:
                dept = self.db.query(Department).filter(
                    Department.name.ilike(str(row.get("Department", "")))
                ).first()
                if not dept:
                    dept = self.db.query(Department).first()

                emp_id = str(row.get("EmployeeNumber", row.get("employee_id", "")))
                if self.db.query(Employee).filter(Employee.employee_id == emp_id).first():
                    continue  # Skip duplicates

                emp = Employee(
                    employee_id=emp_id,
                    first_name=str(row.get("FirstName", f"Emp{emp_id}")),
                    last_name=str(row.get("LastName", "Sample")),
                    email=str(row.get("Email", f"emp{emp_id}@company.com")),
                    department_id=dept.id,
                    job_role=str(row.get("JobRole", "Unknown")),
                    job_level=int(row.get("JobLevel", 1)),
                    hire_date=date.today(),
                    monthly_income=float(row.get("MonthlyIncome", 3000)),
                    job_satisfaction=float(row.get("JobSatisfaction", 3)),
                    environment_satisfaction=float(row.get("EnvironmentSatisfaction", 3)),
                    relationship_satisfaction=float(row.get("RelationshipSatisfaction", 3)),
                    work_life_balance=float(row.get("WorkLifeBalance", 3)),
                    job_involvement=float(row.get("JobInvolvement", 3)),
                    performance_rating=float(row.get("PerformanceRating", 3)),
                    overtime="Yes" in str(row.get("OverTime", "No")),
                    business_travel=str(row.get("BusinessTravel", "Non-Travel")),
                    distance_from_home=int(row.get("DistanceFromHome", 0)),
                    total_working_years=int(row.get("TotalWorkingYears", 0)),
                    years_at_company=float(row.get("YearsAtCompany", 0)),
                    years_in_current_role=float(row.get("YearsInCurrentRole", 0)),
                    years_since_last_promotion=float(row.get("YearsSinceLastPromotion", 0)),
                    years_with_curr_manager=float(row.get("YearsWithCurrManager", 0)),
                    num_companies_worked=int(row.get("NumCompaniesWorked", 0)),
                    training_times_last_year=int(row.get("TrainingTimesLastYear", 0)),
                    attrition=str(row.get("Attrition", "No")).strip() in ["Yes", "1", "True", True],
                    stock_option_level=int(row.get("StockOptionLevel", 0)),
                    salary_hike_percent=float(row.get("PercentSalaryHike", 0)),
                )
                self.db.add(emp)
                imported += 1
            except Exception as e:
                errors.append({"row": emp_id, "error": str(e)})

        self.db.commit()
        return {"imported": imported, "errors": errors, "total": imported + len(errors)}
