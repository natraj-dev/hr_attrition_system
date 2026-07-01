from app.core.security import get_password_hash
from app.models.notification import Notification, Report, AuditLog, SecurityLog, NotificationType, ReportType, ReportFormat
from app.models.prediction import MLModel, Prediction, RiskScore, ModelStatus
from app.models.employee import Employee, EmploymentStatus, Gender, MaritalStatus, EducationLevel
from app.models.department import Department, DepartmentRiskScore
from app.models.user import User, UserRole
from app.db.session import SessionLocal, engine, Base
import uuid
import random
from sqlalchemy.orm import Session
from datetime import date, datetime, timedelta
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))


random.seed(42)

DEPARTMENTS = [
    {"name": "Engineering", "code": "ENG",
        "description": "Software and Systems Engineering"},
    {"name": "Human Resources", "code": "HR", "description": "People Operations"},
    {"name": "Sales", "code": "SALES", "description": "Revenue Generation"},
    {"name": "Marketing", "code": "MKT", "description": "Brand and Growth"},
    {"name": "Finance", "code": "FIN", "description": "Financial Operations"},
    {"name": "Operations", "code": "OPS", "description": "Business Operations"},
    {"name": "Customer Success", "code": "CS",
        "description": "Customer Support and Success"},
    {"name": "Research & Development", "code": "RND",
        "description": "Innovation and Research"},
    {"name": "Legal", "code": "LEG", "description": "Legal and Compliance"},
    {"name": "IT", "code": "IT", "description": "Information Technology"},
]

JOB_ROLES = [
    "Software Engineer", "Senior Software Engineer", "Engineering Manager",
    "HR Specialist", "HR Manager", "Recruiter",
    "Sales Representative", "Account Executive", "Sales Manager",
    "Marketing Analyst", "Marketing Manager", "Content Writer",
    "Financial Analyst", "Finance Manager", "Accountant",
    "Operations Analyst", "Operations Manager",
    "Customer Success Manager", "Support Specialist",
    "Research Scientist", "Data Analyst", "Data Scientist",
    "Legal Counsel", "Compliance Officer",
    "IT Support", "System Administrator", "DevOps Engineer",
]

FIRST_NAMES = [
    "Aarav", "Priya", "Rahul", "Ananya", "Vikram", "Sneha", "Arjun", "Meera",
    "Karthik", "Divya", "Siddharth", "Pooja", "Ravi", "Neha", "Suresh",
    "Kavya", "Manish", "Deepa", "Arun", "Sunita", "Rajesh", "Lakshmi",
    "Vijay", "Geeta", "Sanjay", "Rekha", "Amit", "Sunita", "Nikhil", "Puja",
    "James", "Sarah", "Michael", "Emma", "David", "Olivia", "Daniel", "Sophie",
    "Chris", "Jennifer", "Robert", "Amanda", "Mark", "Lisa", "Paul", "Karen",
]

LAST_NAMES = [
    "Sharma", "Patel", "Singh", "Kumar", "Gupta", "Mehta", "Joshi", "Verma",
    "Reddy", "Nair", "Iyer", "Pillai", "Menon", "Agarwal", "Bose",
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Wilson", "Taylor", "Anderson", "Thomas", "Jackson", "White",
]


def seed_departments(db: Session):
    depts = []
    for d in DEPARTMENTS:
        existing = db.query(Department).filter(
            Department.code == d["code"]).first()
        if not existing:
            dept = Department(**d)
            db.add(dept)
            depts.append(dept)
        else:
            depts.append(existing)
    db.commit()
    print(f"  ✓ {len(DEPARTMENTS)} departments seeded")
    return depts


def seed_employees(db: Session, departments: list, count: int = 200):
    created = 0
    for i in range(1, count + 1):
        emp_id = f"EMP{i:04d}"
        if db.query(Employee).filter(Employee.employee_id == emp_id).first():
            continue

        dept = random.choice(departments)
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        years_company = random.uniform(0.5, 20)
        hire_date = date.today() - timedelta(days=int(years_company * 365))
        dob = date.today() - timedelta(days=random.randint(22 * 365, 58 * 365))
        monthly_income = random.uniform(2000, 20000)
        overtime = random.random() < 0.28
        job_sat = random.uniform(1, 5)
        work_balance = random.uniform(1, 5)
        is_attrited = (
            (overtime and random.random() < 0.4) or
            (job_sat < 2 and random.random() < 0.5) or
            (work_balance < 2 and random.random() < 0.35) or
            random.random() < 0.12
        )

        risk_score = random.uniform(0.1, 0.9)
        if is_attrited:
            risk_score = random.uniform(0.5, 0.95)
        if risk_score >= 0.75:
            risk_level = "critical"
        elif risk_score >= 0.5:
            risk_level = "high"
        elif risk_score >= 0.25:
            risk_level = "medium"
        else:
            risk_level = "low"

        emp = Employee(
            employee_id=emp_id,
            first_name=first,
            last_name=last,
            email=f"{first.lower()}.{last.lower()}{i}@company.com",
            phone=f"+91 9{random.randint(100000000, 999999999)}",
            date_of_birth=dob,
            gender=random.choice(list(Gender)),
            marital_status=random.choice(list(MaritalStatus)),
            education_level=random.choice(list(EducationLevel)),
            education_field=random.choice(
                ["Computer Science", "Business", "Engineering", "Arts", "Science"]),
            num_dependents=random.randint(0, 4),
            department_id=dept.id,
            job_role=random.choice(JOB_ROLES),
            job_level=random.randint(1, 5),
            hire_date=hire_date,
            years_at_company=round(years_company, 1),
            years_in_current_role=round(random.uniform(0, years_company), 1),
            years_since_last_promotion=round(
                random.uniform(0, min(years_company, 8)), 1),
            years_with_curr_manager=round(
                random.uniform(0, min(years_company, 8)), 1),
            employment_status=EmploymentStatus.RESIGNED if is_attrited else EmploymentStatus.ACTIVE,
            termination_date=date.today() - timedelta(days=random.randint(1, 365)
                                                      ) if is_attrited else None,
            monthly_income=round(monthly_income, 2),
            hourly_rate=round(monthly_income / 160, 2),
            daily_rate=round(monthly_income / 20, 2),
            salary_hike_percent=round(random.uniform(5, 25), 1),
            stock_option_level=random.randint(0, 3),
            business_travel=random.choice(
                ["Non-Travel", "Travel_Rarely", "Travel_Frequently"]),
            distance_from_home=random.randint(1, 50),
            remote_work_percent=random.randint(0, 100),
            overtime=overtime,
            standard_hours=40,
            job_satisfaction=round(job_sat, 1),
            environment_satisfaction=round(random.uniform(1, 5), 1),
            relationship_satisfaction=round(random.uniform(1, 5), 1),
            work_life_balance=round(work_balance, 1),
            job_involvement=round(random.uniform(1, 5), 1),
            manager_rating=round(random.uniform(1, 5), 1),
            performance_rating=round(random.uniform(1, 5), 1),
            num_projects=random.randint(1, 10),
            training_times_last_year=random.randint(0, 6),
            total_working_years=random.randint(0, 30),
            num_companies_worked=random.randint(0, 8),
            attrition=is_attrited,
            attrition_date=date.today() - timedelta(days=random.randint(1, 365)
                                                    ) if is_attrited else None,
            risk_score=round(risk_score, 4),
            risk_level=risk_level,
            location=random.choice(
                ["Mumbai", "Bangalore", "Delhi", "Hyderabad", "Chennai", "Pune"]),
            country="India",
        )
        db.add(emp)
        created += 1

        if created % 50 == 0:
            db.commit()

    db.commit()
    print(f"  ✓ {created} employees seeded")

    # Update department stats
    for dept in departments:
        emps = db.query(Employee).filter(Employee.department_id ==
                                         dept.id, Employee.is_deleted == False).all()
        total = len(emps)
        active = sum(1 for e in emps if e.employment_status ==
                     EmploymentStatus.ACTIVE)
        attrited = sum(1 for e in emps if e.attrition)
        dept.employee_count = active
        dept.attrition_rate = round(
            (attrited / total * 100) if total > 0 else 0, 2)
        dept.avg_satisfaction = round(
            sum(e.job_satisfaction for e in emps) / total, 2) if total > 0 else 0
        dept.risk_score = round(random.uniform(20, 75), 1)
    db.commit()


def seed_notifications(db: Session):
    notifications = [
        {"type": NotificationType.HIGH_RISK_ALERT, "title": "High Risk Alert",
         "message": "3 employees identified as high attrition risk in Engineering", "data": {"dept": "Engineering"}},
        {"type": NotificationType.MODEL_TRAINED, "title": "ML Model Training Complete",
         "message": "XGBoost model trained with 92.3% accuracy", "data": {"accuracy": 0.923}},
        {"type": NotificationType.PREDICTION_COMPLETE, "title": "Batch Prediction Complete",
         "message": "Batch prediction completed for 150 active employees", "data": {"count": 150}},
        {"type": NotificationType.SYSTEM, "title": "System Initialization",
         "message": "HR Attrition System initialized and ready", "data": {}},
        {"type": NotificationType.WARNING, "title": "Attrition Rate Increase",
         "message": "Sales department attrition rate increased by 5% this month", "data": {"dept": "Sales"}},
    ]
    for n in notifications:
        db.add(Notification(**n))
    db.commit()
    print(f"  ✓ {len(notifications)} notifications seeded")


def seed_audit_logs(db: Session, users: list):
    actions = [
        "USER_LOGIN", "EMPLOYEE_CREATED", "EMPLOYEE_UPDATED",
        "PREDICTION_MADE", "ML_TRAIN_STARTED", "REPORT_GENERATED",
        "USER_SIGNUP", "PASSWORD_CHANGED",
    ]
    for i in range(30):
        db.add(AuditLog(
            user_id=random.choice(users).id if users else None,
            action=random.choice(actions),
            resource_type=random.choice(
                ["user", "employee", "ml_model", "report"]),
            resource_id=str(uuid.uuid4()),
            description=f"Sample audit log {i + 1}",
            ip_address=f"192.168.1.{random.randint(1, 254)}",
            severity=random.choice(["info", "info", "info", "warning"]),
            created_at=datetime.utcnow() - timedelta(days=random.randint(0, 30)),
        ))
    db.commit()
    print("  ✓ 30 audit logs seeded")


def seed_security_logs(db: Session):
    events = [
        ("LOGIN_SUCCESS", "info"), ("LOGIN_FAILED_WRONG_PASSWORD", "warning"),
        ("USER_REGISTERED", "info"), ("PASSWORD_CHANGED", "info"),
        ("ACCOUNT_LOCKED", "warning"),
    ]
    for i in range(20):
        event, severity = random.choice(events)
        db.add(SecurityLog(
            event_type=event,
            ip_address=f"192.168.1.{random.randint(1, 254)}",
            severity=severity,
            is_threat=severity == "warning" and random.random() < 0.3,
            description=f"Security event: {event}",
            created_at=datetime.utcnow() - timedelta(days=random.randint(0, 15)),
        ))
    db.commit()
    print("  ✓ 20 security logs seeded")


def seed_sample_reports(db: Session):
    report_types = [
        (ReportType.ATTRITION, "Monthly Attrition Report"),
        (ReportType.RISK, "High Risk Employees Q4"),
        (ReportType.DEPARTMENT, "Department Analytics Overview"),
        (ReportType.ANALYTICS, "Executive Analytics Summary"),
    ]
    for rtype, rname in report_types:
        db.add(Report(
            name=rname,
            description=f"Auto-generated sample report",
            report_type=rtype,
            format=ReportFormat.PDF,
            status="pending",
            parameters={"auto_generated": True},
        ))
    db.commit()
    print(f"  ✓ {len(report_types)} sample reports seeded")


def run_seed():
    print("\n🌱 Starting database seed...")
    Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()
    try:
        print("\n[1/6] Seeding departments...")
        departments = seed_departments(db)

        print("[2/6] Seeding employees...")
        seed_employees(db, departments, count=200)

        print("[3/6] Seeding notifications...")
        seed_notifications(db)

        print("[4/6] Seeding audit logs...")
        users = db.query(User).all()
        seed_audit_logs(db, users)

        print("[5/6] Seeding security logs...")
        seed_security_logs(db)

        print("[6/6] Seeding sample reports...")
        seed_sample_reports(db)

        print("\n✅ Seed complete!")
        print("\n📌 Note: Create users via /api/v1/auth/signup")
        print(
            "   Available roles: admin, hr_manager, hr_analyst, department_manager, viewer")

    except Exception as e:
        db.rollback()
        print(f"\n❌ Seed failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
