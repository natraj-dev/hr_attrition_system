import os
import io
import csv
import logging
from datetime import datetime, date
from pathlib import Path
from typing import Optional, Dict, Any, List
from uuid import UUID
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.employee import Employee, EmploymentStatus
from app.models.department import Department
from app.models.prediction import Prediction, MLModel
from app.models.notification import Report, ReportType, ReportFormat

logger = logging.getLogger(__name__)


class ReportService:
    def __init__(self, db: Session):
        self.db = db
        self.reports_dir = Path(settings.UPLOAD_DIR) / "reports"
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def generate_report(self, report_id: UUID) -> Report:
        report = self.db.query(Report).filter(Report.id == report_id).first()
        if not report:
            raise ValueError(f"Report {report_id} not found")

        report.status = "generating"
        self.db.commit()

        try:
            if report.format == ReportFormat.PDF:
                file_path = self._generate_pdf(report)
            elif report.format == ReportFormat.EXCEL:
                file_path = self._generate_excel(report)
            elif report.format == ReportFormat.CSV:
                file_path = self._generate_csv(report)
            else:
                raise ValueError(f"Unsupported format: {report.format}")

            report.file_path = str(file_path)
            report.file_size = file_path.stat().st_size
            report.status = "ready"
            report.completed_at = datetime.utcnow()
            self.db.commit()
        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            report.status = "failed"
            report.error_message = str(e)
            self.db.commit()
            raise

        return report

    def _generate_pdf(self, report: Report) -> Path:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.platypus import HRFlowable

        file_path = self.reports_dir / f"{report.id}_{report.report_type.value}.pdf"
        doc = SimpleDocTemplate(str(file_path), pagesize=A4)
        styles = getSampleStyleSheet()

        # Custom styles
        title_style = ParagraphStyle(
            "CustomTitle", parent=styles["Title"],
            fontSize=24, spaceAfter=20, textColor=colors.HexColor("#1a1a2e"),
        )
        heading_style = ParagraphStyle(
            "CustomHeading", parent=styles["Heading2"],
            fontSize=14, spaceAfter=10, textColor=colors.HexColor("#4f46e5"),
        )
        body_style = styles["Normal"]

        story = []

        # Header
        story.append(Paragraph(f"HR Attrition System Report", title_style))
        story.append(Paragraph(f"Report: {report.name}", heading_style))
        story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", body_style))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#4f46e5")))
        story.append(Spacer(1, 0.2 * inch))

        if report.report_type == ReportType.ATTRITION:
            story.extend(self._pdf_attrition_section(styles, heading_style, body_style))
        elif report.report_type == ReportType.RISK:
            story.extend(self._pdf_risk_section(styles, heading_style, body_style))
        elif report.report_type == ReportType.DEPARTMENT:
            story.extend(self._pdf_department_section(styles, heading_style, body_style))
        elif report.report_type == ReportType.ML_PERFORMANCE:
            story.extend(self._pdf_ml_section(styles, heading_style, body_style))
        else:
            story.extend(self._pdf_analytics_section(styles, heading_style, body_style))

        doc.build(story)
        return file_path

    def _pdf_attrition_section(self, styles, heading_style, body_style):
        from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        from reportlab.lib.units import inch

        story = []
        employees = self.db.query(Employee).filter(Employee.is_deleted == False).all()
        total = len(employees)
        attrited = sum(1 for e in employees if e.attrition)
        rate = (attrited / total * 100) if total > 0 else 0

        story.append(Paragraph("Attrition Overview", heading_style))
        summary_data = [
            ["Metric", "Value"],
            ["Total Employees", str(total)],
            ["Attrition Count", str(attrited)],
            ["Attrition Rate", f"{rate:.1f}%"],
            ["Active Employees", str(total - attrited)],
        ]
        t = Table(summary_data, colWidths=[3 * inch, 2 * inch])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(t)
        story.append(Spacer(1, 0.3 * inch))

        # By Department
        story.append(Paragraph("Attrition by Department", heading_style))
        dept_data = [["Department", "Employees", "Attrition", "Rate"]]
        depts = self.db.query(Department).filter(Department.is_active == True).all()
        for dept in depts:
            dept_emps = [e for e in employees if str(e.department_id) == str(dept.id)]
            dept_att = sum(1 for e in dept_emps if e.attrition)
            dept_rate = (dept_att / len(dept_emps) * 100) if dept_emps else 0
            dept_data.append([dept.name, str(len(dept_emps)), str(dept_att), f"{dept_rate:.1f}%"])

        if len(dept_data) > 1:
            t2 = Table(dept_data, colWidths=[2.5 * inch, 1.5 * inch, 1.5 * inch, 1.5 * inch])
            t2.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]))
            story.append(t2)

        return story

    def _pdf_risk_section(self, styles, heading_style, body_style):
        from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        from reportlab.lib.units import inch

        story = []
        story.append(Paragraph("Risk Assessment Report", heading_style))

        high_risk = self.db.query(Employee).filter(
            Employee.is_deleted == False,
            Employee.risk_level.in_(["high", "critical"])
        ).order_by(Employee.risk_score.desc()).limit(20).all()

        risk_data = [["Employee", "Role", "Risk Score", "Risk Level"]]
        for emp in high_risk:
            risk_data.append([
                emp.full_name,
                emp.job_role,
                f"{(emp.risk_score or 0):.1%}",
                (emp.risk_level or "unknown").upper(),
            ])

        if len(risk_data) > 1:
            t = Table(risk_data, colWidths=[2.5 * inch, 2 * inch, 1.5 * inch, 1.5 * inch])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dc2626")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fef2f2")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]))
            story.append(t)
        else:
            story.append(Paragraph("No high-risk employees identified.", body_style))

        return story

    def _pdf_department_section(self, styles, heading_style, body_style):
        from reportlab.platypus import Paragraph, Table, TableStyle
        from reportlab.lib import colors
        from reportlab.lib.units import inch

        story = []
        story.append(Paragraph("Department Analytics", heading_style))

        depts = self.db.query(Department).filter(Department.is_active == True).all()
        dept_data = [["Department", "Employees", "Attrition Rate", "Avg Satisfaction", "Risk Score"]]
        for dept in depts:
            dept_data.append([
                dept.name, str(dept.employee_count),
                f"{dept.attrition_rate:.1f}%",
                f"{dept.avg_satisfaction:.2f}",
                f"{dept.risk_score:.1f}",
            ])

        t = Table(dept_data, colWidths=[2 * inch, 1.2 * inch, 1.5 * inch, 1.5 * inch, 1.3 * inch])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(t)
        return story

    def _pdf_analytics_section(self, styles, heading_style, body_style):
        from reportlab.platypus import Paragraph, Spacer
        story = []
        story.append(Paragraph("Analytics Summary", heading_style))
        story.append(Paragraph(f"Report generated on {date.today().isoformat()}", body_style))
        story.append(Spacer(1, 0.2))
        story.extend(self._pdf_attrition_section(styles, heading_style, body_style))
        return story

    def _pdf_ml_section(self, styles, heading_style, body_style):
        from reportlab.platypus import Paragraph, Table, TableStyle
        from reportlab.lib import colors
        from reportlab.lib.units import inch

        story = []
        story.append(Paragraph("ML Model Performance", heading_style))

        models = self.db.query(MLModel).order_by(MLModel.created_at.desc()).limit(10).all()
        model_data = [["Model", "Accuracy", "F1 Score", "ROC-AUC", "Status"]]
        for m in models:
            model_data.append([
                m.name,
                f"{(m.accuracy or 0):.3f}",
                f"{(m.f1_score or 0):.3f}",
                f"{(m.roc_auc or 0):.3f}",
                "✓ Deployed" if m.is_deployed else m.status.value,
            ])

        if len(model_data) > 1:
            t = Table(model_data, colWidths=[2 * inch, 1.3 * inch, 1.3 * inch, 1.3 * inch, 1.5 * inch])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#059669")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0fdf4")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]))
            story.append(t)
        return story

    def _generate_excel(self, report: Report) -> Path:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter

        file_path = self.reports_dir / f"{report.id}_{report.report_type.value}.xlsx"
        wb = openpyxl.Workbook()

        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="4f46e5")

        if report.report_type in [ReportType.EMPLOYEE, ReportType.ATTRITION, ReportType.ANALYTICS]:
            ws = wb.active
            ws.title = "Employees"
            headers = [
                "Employee ID", "Full Name", "Email", "Department", "Job Role",
                "Job Level", "Monthly Income", "Years at Company", "Employment Status",
                "Attrition", "Risk Score", "Risk Level", "Job Satisfaction",
                "Performance Rating", "Hire Date",
            ]
            for col, h in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=h)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center")
                ws.column_dimensions[get_column_letter(col)].width = 18

            employees = self.db.query(Employee).filter(Employee.is_deleted == False).all()
            for row, emp in enumerate(employees, 2):
                dept_name = emp.department.name if emp.department else ""
                row_data = [
                    emp.employee_id, emp.full_name, emp.email, dept_name,
                    emp.job_role, emp.job_level, emp.monthly_income,
                    round(emp.years_at_company, 1), emp.employment_status.value,
                    "Yes" if emp.attrition else "No",
                    round(emp.risk_score or 0, 3), emp.risk_level or "",
                    emp.job_satisfaction, emp.performance_rating,
                    str(emp.hire_date),
                ]
                for col, val in enumerate(row_data, 1):
                    ws.cell(row=row, column=col, value=val)

        elif report.report_type == ReportType.DEPARTMENT:
            ws = wb.active
            ws.title = "Departments"
            headers = ["Department", "Code", "Employee Count", "Attrition Rate", "Avg Satisfaction", "Risk Score"]
            for col, h in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=h)
                cell.font = header_font
                cell.fill = header_fill

            depts = self.db.query(Department).filter(Department.is_active == True).all()
            for row, dept in enumerate(depts, 2):
                row_data = [dept.name, dept.code, dept.employee_count,
                            dept.attrition_rate, dept.avg_satisfaction, dept.risk_score]
                for col, val in enumerate(row_data, 1):
                    ws.cell(row=row, column=col, value=val)

        wb.save(str(file_path))
        return file_path

    def _generate_csv(self, report: Report) -> Path:
        file_path = self.reports_dir / f"{report.id}_{report.report_type.value}.csv"

        employees = self.db.query(Employee).filter(Employee.is_deleted == False).all()
        with open(file_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "employee_id", "full_name", "email", "department", "job_role",
                "job_level", "monthly_income", "years_at_company", "employment_status",
                "attrition", "risk_score", "risk_level", "job_satisfaction", "performance_rating",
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

        return file_path
