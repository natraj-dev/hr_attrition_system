import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.username = settings.SMTP_USERNAME
        self.password = settings.SMTP_PASSWORD
        self.from_email = settings.SMTP_FROM
        self.mock = settings.MOCK_EMAIL

    def send_email(self, to_email: str, subject: str, html_content: str, text_content: str = ""):
        if self.mock:
            logger.info(f"[MOCK EMAIL] To: {to_email} | Subject: {subject}")
            logger.debug(f"[MOCK EMAIL] Content: {text_content or html_content[:200]}")
            return True

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.from_email
            msg["To"] = to_email

            if text_content:
                msg.attach(MIMEText(text_content, "plain"))
            msg.attach(MIMEText(html_content, "html"))

            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                if settings.SMTP_TLS:
                    server.starttls()
                server.login(self.username, self.password)
                server.sendmail(self.from_email, to_email, msg.as_string())

            logger.info(f"Email sent to {to_email}: {subject}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")
            return False

    def send_verification_email(self, email: str, name: str, token: str):
        verify_url = f"http://localhost:5173/verify-email?token={token}"
        subject = f"Verify Your Email - {settings.APP_NAME}"
        html = f"""
        <html><body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: #1a1a2e; color: white; padding: 30px; border-radius: 10px 10px 0 0;">
          <h1 style="margin: 0; color: #4f46e5;">HR Attrition System</h1>
        </div>
        <div style="padding: 30px; background: #f9fafb; border-radius: 0 0 10px 10px;">
          <h2>Hello, {name}!</h2>
          <p>Please verify your email address to complete registration.</p>
          <a href="{verify_url}" style="background: #4f46e5; color: white; padding: 12px 24px; 
             border-radius: 6px; text-decoration: none; display: inline-block; margin: 20px 0;">
            Verify Email
          </a>
          <p style="color: #666; font-size: 14px;">This link expires in 24 hours.</p>
          <p style="color: #999; font-size: 12px;">Token: {token}</p>
        </div></body></html>
        """
        return self.send_email(email, subject, html, f"Verify your email: {verify_url}")

    def send_password_reset_email(self, email: str, name: str, token: str):
        reset_url = f"http://localhost:5173/reset-password?token={token}"
        subject = f"Password Reset - {settings.APP_NAME}"
        html = f"""
        <html><body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: #1a1a2e; color: white; padding: 30px; border-radius: 10px 10px 0 0;">
          <h1 style="margin: 0; color: #4f46e5;">Password Reset</h1>
        </div>
        <div style="padding: 30px; background: #f9fafb; border-radius: 0 0 10px 10px;">
          <h2>Hello, {name}!</h2>
          <p>You requested a password reset. Click the button below:</p>
          <a href="{reset_url}" style="background: #dc2626; color: white; padding: 12px 24px; 
             border-radius: 6px; text-decoration: none; display: inline-block; margin: 20px 0;">
            Reset Password
          </a>
          <p style="color: #666; font-size: 14px;">This link expires in 2 hours. If you didn't request this, ignore this email.</p>
          <p style="color: #999; font-size: 12px;">Token: {token}</p>
        </div></body></html>
        """
        return self.send_email(email, subject, html, f"Reset your password: {reset_url}")

    def send_high_risk_alert(self, email: str, employee_name: str, risk_score: float, department: str):
        subject = f"⚠️ High Attrition Risk Alert - {employee_name}"
        html = f"""
        <html><body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: #dc2626; color: white; padding: 30px; border-radius: 10px 10px 0 0;">
          <h1 style="margin: 0;">⚠️ High Risk Alert</h1>
        </div>
        <div style="padding: 30px; background: #fef2f2; border-radius: 0 0 10px 10px;">
          <h2>Employee at High Attrition Risk</h2>
          <table style="width: 100%; border-collapse: collapse;">
            <tr><td style="padding: 8px; font-weight: bold;">Employee:</td><td>{employee_name}</td></tr>
            <tr><td style="padding: 8px; font-weight: bold;">Department:</td><td>{department}</td></tr>
            <tr><td style="padding: 8px; font-weight: bold;">Risk Score:</td><td style="color: #dc2626; font-weight: bold;">{risk_score:.1%}</td></tr>
          </table>
          <p>Please log in to the HR system to view detailed analysis and recommendations.</p>
          <a href="http://localhost:5173/risk" style="background: #dc2626; color: white; padding: 12px 24px; 
             border-radius: 6px; text-decoration: none; display: inline-block; margin: 20px 0;">
            View Risk Dashboard
          </a>
        </div></body></html>
        """
        return self.send_email(email, subject, html)

    def send_model_trained_notification(self, email: str, model_name: str, accuracy: float):
        subject = f"✅ ML Model Training Complete - {model_name}"
        html = f"""
        <html><body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: #059669; color: white; padding: 30px; border-radius: 10px 10px 0 0;">
          <h1 style="margin: 0;">✅ Model Training Complete</h1>
        </div>
        <div style="padding: 30px; background: #f0fdf4; border-radius: 0 0 10px 10px;">
          <h2>Model Successfully Trained</h2>
          <p><strong>Model:</strong> {model_name}</p>
          <p><strong>Accuracy:</strong> {accuracy:.2%}</p>
          <a href="http://localhost:5173/ml" style="background: #059669; color: white; padding: 12px 24px; 
             border-radius: 6px; text-decoration: none; display: inline-block; margin: 20px 0;">
            View ML Dashboard
          </a>
        </div></body></html>
        """
        return self.send_email(email, subject, html)
