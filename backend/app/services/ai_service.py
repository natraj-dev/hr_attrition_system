import httpx
import logging
import json
from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.employee import Employee
from app.models.department import Department
from app.models.prediction import Prediction

logger = logging.getLogger(__name__)


class AIRecommendationService:
    def __init__(self, db: Session):
        self.db = db
        self.provider = settings.AI_PROVIDER

    async def generate_recommendation(
        self,
        recommendation_type: str,
        employee_id: Optional[UUID] = None,
        department_id: Optional[UUID] = None,
        context: Optional[str] = None,
    ) -> str:
        prompt = self._build_prompt(recommendation_type, employee_id, department_id, context)
        try:
            if self.provider == "gemini":
                return await self._call_gemini(prompt)
            elif self.provider == "groq":
                return await self._call_groq(prompt)
            elif self.provider == "openrouter":
                return await self._call_openrouter(prompt)
            elif self.provider == "ollama":
                return await self._call_ollama(prompt)
            else:
                return await self._call_gemini(prompt)
        except Exception as e:
            logger.error(f"AI provider {self.provider} failed: {e}. Falling back.")
            return await self._fallback_recommendation(recommendation_type, employee_id, department_id)

    def _build_prompt(
        self,
        recommendation_type: str,
        employee_id: Optional[UUID] = None,
        department_id: Optional[UUID] = None,
        context: Optional[str] = None,
    ) -> str:
        system_context = (
            "You are an expert HR consultant and people analytics specialist. "
            "Provide actionable, specific, and empathetic recommendations based on the data provided. "
            "Format your response in clear sections with practical steps."
        )

        if employee_id:
            emp = self.db.query(Employee).filter(Employee.id == employee_id).first()
            if emp:
                latest_pred = self.db.query(Prediction).filter(
                    Prediction.employee_id == employee_id
                ).order_by(Prediction.created_at.desc()).first()

                emp_context = f"""
Employee Profile:
- Name: {emp.full_name}
- Role: {emp.job_role} (Level {emp.job_level})
- Tenure: {emp.years_at_company:.1f} years
- Monthly Income: ${emp.monthly_income:,.0f}
- Overtime: {"Yes" if emp.overtime else "No"}
- Job Satisfaction: {emp.job_satisfaction}/5
- Environment Satisfaction: {emp.environment_satisfaction}/5
- Work-Life Balance: {emp.work_life_balance}/5
- Job Involvement: {emp.job_involvement}/5
- Performance Rating: {emp.performance_rating}/5
- Years Since Last Promotion: {emp.years_since_last_promotion:.0f}
- Salary Hike: {emp.salary_hike_percent:.0f}%
- Business Travel: {emp.business_travel}
- Distance from Home: {emp.distance_from_home} km
"""
                if latest_pred:
                    emp_context += f"\nAttrition Risk: {latest_pred.attrition_probability:.1%} ({latest_pred.risk_level} risk)\n"
                    if latest_pred.top_risk_factors:
                        factors = latest_pred.top_risk_factors[:3]
                        emp_context += f"Top Risk Factors: {', '.join(f['label'] for f in factors)}\n"

                if recommendation_type == "retention":
                    prompt = f"{system_context}\n\n{emp_context}\n\nGenerate a detailed, actionable employee retention strategy for this specific employee. Include: 1) Root cause analysis of risk factors, 2) Immediate actions (next 30 days), 3) Medium-term interventions (3-6 months), 4) Manager talking points, 5) Specific benefits or changes to consider."
                elif recommendation_type == "promotion":
                    prompt = f"{system_context}\n\n{emp_context}\n\nAssess this employee's readiness for promotion and career advancement. Include: 1) Current strengths, 2) Gaps to address, 3) Recommended timeline, 4) Specific role suggestions, 5) Development plan."
                elif recommendation_type == "salary":
                    prompt = f"{system_context}\n\n{emp_context}\n\nProvide a compensation analysis and salary adjustment recommendation. Include: 1) Market positioning, 2) Pay equity considerations, 3) Recommended salary range, 4) Performance-based bonuses, 5) Non-monetary benefits to consider."
                else:
                    prompt = f"{system_context}\n\n{emp_context}\n\nProvide a comprehensive HR insights report for this employee covering engagement, performance, development, and risk mitigation."

        elif department_id:
            dept = self.db.query(Department).filter(Department.id == department_id).first()
            if dept:
                dept_context = f"""
Department: {dept.name}
- Employee Count: {dept.employee_count}
- Attrition Rate: {dept.attrition_rate:.1f}%
- Average Satisfaction: {dept.avg_satisfaction:.2f}/5
- Risk Score: {dept.risk_score:.1f}
"""
                prompt = f"{system_context}\n\n{dept_context}\n\nGenerate a department-level HR strategy to improve retention and performance. Include: 1) Key risk areas, 2) Team culture initiatives, 3) Manager coaching recommendations, 4) Workload optimization, 5) Recognition programs."
            else:
                prompt = f"{system_context}\n\nProvide general HR department management recommendations."
        else:
            prompt = f"{system_context}\n\n{context or 'General HR analysis requested.'}\n\nProvide comprehensive HR recommendations for improving employee retention, satisfaction, and performance across the organization."

        return prompt

    async def _call_gemini(self, prompt: str) -> str:
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": 1500, "temperature": 0.7},
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]

    async def _call_groq(self, prompt: str) -> str:
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY not configured")

        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {settings.GROQ_API_KEY}", "Content-Type": "application/json"}
        payload = {
            "model": settings.GROQ_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1500,
            "temperature": 0.7,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

    async def _call_openrouter(self, prompt: str) -> str:
        if not settings.OPENROUTER_API_KEY:
            raise ValueError("OPENROUTER_API_KEY not configured")

        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:5173",
            "X-Title": settings.APP_NAME,
        }
        payload = {
            "model": settings.OPENROUTER_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1500,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

    async def _call_ollama(self, prompt: str) -> str:
        url = f"{settings.OLLAMA_URL}/api/generate"
        payload = {
            "model": settings.OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.7, "num_predict": 1500},
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            return response.json()["response"]

    async def _fallback_recommendation(
        self, recommendation_type: str,
        employee_id: Optional[UUID] = None,
        department_id: Optional[UUID] = None,
    ) -> str:
        """Rule-based fallback when AI is unavailable."""
        if employee_id:
            emp = self.db.query(Employee).filter(Employee.id == employee_id).first()
            if emp:
                recommendations = []
                if emp.overtime:
                    recommendations.append("• Reduce overtime commitments and implement flexible scheduling")
                if emp.job_satisfaction < 3:
                    recommendations.append("• Schedule a 1:1 career development discussion with direct manager")
                if emp.work_life_balance < 3:
                    recommendations.append("• Consider remote work options or flexible hours")
                if emp.years_since_last_promotion > 3:
                    recommendations.append("• Initiate a promotion review and set a clear career roadmap")
                if emp.salary_hike_percent < 12:
                    recommendations.append("• Conduct a market salary benchmarking and consider a raise")
                if not recommendations:
                    recommendations.append("• Continue current engagement and schedule regular check-ins")

                return f"""**Retention Recommendations for {emp.full_name}**

Based on the employee profile analysis:

{chr(10).join(recommendations)}

**Immediate Actions (Next 30 Days):**
• Schedule a confidential stay interview
• Review current workload and redistribute if needed
• Acknowledge recent contributions and achievements

**Medium-Term Strategy:**
• Create a written Individual Development Plan
• Set clear promotion criteria and timeline
• Enhance benefits package based on employee preferences

*Note: AI service temporarily unavailable. These are rule-based recommendations.*"""

        return """**General HR Retention Recommendations**

1. **Immediate Actions:** Conduct stay interviews with high-risk employees
2. **Compensation Review:** Benchmark salaries against market rates
3. **Career Development:** Create clear promotion pathways
4. **Work Environment:** Survey team on environment and culture
5. **Flexibility:** Implement flexible work arrangements where possible

*Note: AI service temporarily unavailable. Configure AI_PROVIDER in settings for personalized recommendations.*"""

    async def generate_hr_summary(self) -> str:
        """Generate an executive HR summary report."""
        from sqlalchemy import func
        from app.models.employee import Employee, EmploymentStatus

        total = self.db.query(func.count(Employee.id)).filter(Employee.is_deleted == False).scalar()
        active = self.db.query(func.count(Employee.id)).filter(
            Employee.is_deleted == False,
            Employee.employment_status == EmploymentStatus.ACTIVE
        ).scalar()
        attrition = self.db.query(func.count(Employee.id)).filter(
            Employee.is_deleted == False, Employee.attrition == True
        ).scalar()
        high_risk = self.db.query(func.count(Employee.id)).filter(
            Employee.is_deleted == False, Employee.risk_level.in_(["high", "critical"])
        ).scalar()

        context = f"""
HR Organization Summary:
- Total Workforce: {total} employees
- Active Employees: {active}
- Attrition Count: {attrition} ({(attrition/total*100) if total > 0 else 0:.1f}%)
- High Risk Employees: {high_risk}

Generate an executive HR summary report with key insights, trends, and strategic recommendations for the leadership team. Include sections on: workforce health, attrition trends, risk mitigation priorities, and HR action plan for next quarter.
"""
        return await self.generate_recommendation("summary", context=context)
