from sqlalchemy.orm import Session
from fastapi import HTTPException, status, Request
from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID
import logging

from app.models.user import User, UserSession, UserRole
from app.models.notification import SecurityLog
from app.schemas.user import UserCreate, LoginRequest, UserResponse, TokenResponse
from app.core.security import (
    get_password_hash, verify_password, create_access_token, create_refresh_token,
    decode_token, generate_verification_token, generate_reset_token, check_password_strength
)
from app.core.config import settings
from app.services.email_service import EmailService

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.email_service = EmailService()

    def register_user(self, user_data: UserCreate, request: Optional[Request] = None) -> User:
        # Check email uniqueness
        if self.db.query(User).filter(User.email == user_data.email).first():
            raise HTTPException(status_code=400, detail="Email already registered")
        if self.db.query(User).filter(User.username == user_data.username).first():
            raise HTTPException(status_code=400, detail="Username already taken")

        # Validate password strength
        strength = check_password_strength(user_data.password)
        if not strength["valid"]:
            raise HTTPException(status_code=400, detail="; ".join(strength["issues"]))

        verification_token = generate_verification_token()
        expires = datetime.utcnow() + timedelta(hours=24)

        user = User(
            email=user_data.email,
            username=user_data.username,
            full_name=user_data.full_name,
            hashed_password=get_password_hash(user_data.password),
            role=user_data.role,
            department_id=user_data.department_id,
            verification_token=verification_token,
            verification_token_expires=expires,
            is_verified=settings.MOCK_EMAIL,  # auto-verify in mock mode
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        # Send verification email
        if not settings.MOCK_EMAIL:
            self.email_service.send_verification_email(user.email, user.full_name, verification_token)
        else:
            logger.info(f"[MOCK EMAIL] Verification token for {user.email}: {verification_token}")

        self._log_security_event("USER_REGISTERED", user_id=user.id, request=request)
        return user

    def login(self, login_data: LoginRequest, request: Optional[Request] = None) -> TokenResponse:
        user = self.db.query(User).filter(
            User.email == login_data.email,
            User.is_deleted == False,
        ).first()

        if not user:
            self._log_security_event("LOGIN_FAILED_USER_NOT_FOUND", request=request,
                                     meta_data={"email": login_data.email})
            raise HTTPException(status_code=401, detail="Invalid email or password")

        # Check account lock
        if user.locked_until and user.locked_until > datetime.utcnow():
            raise HTTPException(status_code=423, detail=f"Account locked until {user.locked_until}")

        if not verify_password(login_data.password, user.hashed_password):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                user.locked_until = datetime.utcnow() + timedelta(minutes=30)
                self._log_security_event("ACCOUNT_LOCKED", user_id=user.id, request=request,
                                         severity="warning")
            self.db.commit()
            self._log_security_event("LOGIN_FAILED_WRONG_PASSWORD", user_id=user.id, request=request)
            raise HTTPException(status_code=401, detail="Invalid email or password")

        if not user.is_active:
            raise HTTPException(status_code=403, detail="Account deactivated")

        # MFA check
        if user.mfa_enabled:
            if not login_data.mfa_token:
                raise HTTPException(status_code=428, detail="MFA token required")
            from app.core.security import verify_mfa_token
            if not verify_mfa_token(user.mfa_secret, login_data.mfa_token):
                raise HTTPException(status_code=401, detail="Invalid MFA token")

        # Reset failed attempts
        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login = datetime.utcnow()
        user.last_login_ip = request.client.host if request and request.client else None

        # Create tokens
        token_data = {"sub": str(user.id), "role": user.role.value, "email": user.email}
        access_token = create_access_token(token_data)

        expire_days = 30 if login_data.remember_me else settings.REFRESH_TOKEN_EXPIRE_DAYS
        refresh_token = create_refresh_token(token_data, timedelta(days=expire_days))

        # Save session
        session = UserSession(
            user_id=user.id,
            refresh_token=refresh_token,
            device_info=request.headers.get("user-agent", "Unknown") if request else "Unknown",
            ip_address=request.client.host if request and request.client else None,
            remember_me=login_data.remember_me,
            expires_at=datetime.utcnow() + timedelta(days=expire_days),
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(user)

        self._log_security_event("LOGIN_SUCCESS", user_id=user.id, request=request)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
        )

    def refresh_access_token(self, refresh_token: str) -> TokenResponse:
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        session = self.db.query(UserSession).filter(
            UserSession.refresh_token == refresh_token,
            UserSession.is_active == True,
            UserSession.expires_at > datetime.utcnow(),
        ).first()

        if not session:
            raise HTTPException(status_code=401, detail="Session expired or revoked")

        user = self.db.query(User).filter(
            User.id == session.user_id,
            User.is_active == True,
        ).first()

        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        token_data = {"sub": str(user.id), "role": user.role.value, "email": user.email}
        new_access_token = create_access_token(token_data)
        session.last_used = datetime.utcnow()
        self.db.commit()

        return TokenResponse(
            access_token=new_access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
        )

    def logout(self, refresh_token: str, user_id: UUID):
        session = self.db.query(UserSession).filter(
            UserSession.refresh_token == refresh_token,
            UserSession.user_id == user_id,
        ).first()
        if session:
            session.is_active = False
            session.revoked_at = datetime.utcnow()
            self.db.commit()

    def logout_all_sessions(self, user_id: UUID):
        self.db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True,
        ).update({"is_active": False, "revoked_at": datetime.utcnow()})
        self.db.commit()

    def verify_email(self, token: str) -> User:
        user = self.db.query(User).filter(
            User.verification_token == token,
            User.verification_token_expires > datetime.utcnow(),
        ).first()
        if not user:
            raise HTTPException(status_code=400, detail="Invalid or expired verification token")
        user.is_verified = True
        user.verification_token = None
        user.verification_token_expires = None
        self.db.commit()
        return user

    def forgot_password(self, email: str):
        user = self.db.query(User).filter(User.email == email).first()
        if not user:
            return  # Silent fail for security

        reset_token = generate_reset_token()
        user.reset_token = reset_token
        user.reset_token_expires = datetime.utcnow() + timedelta(hours=2)
        self.db.commit()

        if not settings.MOCK_EMAIL:
            self.email_service.send_password_reset_email(user.email, user.full_name, reset_token)
        else:
            logger.info(f"[MOCK EMAIL] Password reset token for {user.email}: {reset_token}")

    def reset_password(self, token: str, new_password: str) -> User:
        user = self.db.query(User).filter(
            User.reset_token == token,
            User.reset_token_expires > datetime.utcnow(),
        ).first()
        if not user:
            raise HTTPException(status_code=400, detail="Invalid or expired reset token")

        strength = check_password_strength(new_password)
        if not strength["valid"]:
            raise HTTPException(status_code=400, detail="; ".join(strength["issues"]))

        user.hashed_password = get_password_hash(new_password)
        user.reset_token = None
        user.reset_token_expires = None
        # Revoke all sessions
        self.logout_all_sessions(user.id)
        self.db.commit()
        return user

    def get_user_sessions(self, user_id: UUID):
        return self.db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True,
        ).all()

    def revoke_session(self, session_id: UUID, user_id: UUID):
        session = self.db.query(UserSession).filter(
            UserSession.id == session_id,
            UserSession.user_id == user_id,
        ).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        session.is_active = False
        session.revoked_at = datetime.utcnow()
        self.db.commit()

    def setup_mfa(self, user_id: UUID):
        from app.core.security import generate_mfa_secret
        import pyotp, qrcode, io, base64
        user = self.db.query(User).filter(User.id == user_id).first()
        secret = generate_mfa_secret()
        totp = pyotp.TOTP(secret)
        provisioning_uri = totp.provisioning_uri(name=user.email, issuer_name=settings.APP_NAME)
        # Generate QR code as base64
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(provisioning_uri)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        qr_base64 = base64.b64encode(buf.getvalue()).decode()
        # Store secret temporarily (not enabled yet until verified)
        user.mfa_secret = secret
        self.db.commit()
        return {"secret": secret, "qr_code_url": f"data:image/png;base64,{qr_base64}", "backup_codes": []}

    def enable_mfa(self, user_id: UUID, token: str):
        from app.core.security import verify_mfa_token
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user.mfa_secret:
            raise HTTPException(status_code=400, detail="MFA not set up. Call /auth/mfa/setup first.")
        if not verify_mfa_token(user.mfa_secret, token):
            raise HTTPException(status_code=400, detail="Invalid MFA token")
        user.mfa_enabled = True
        self.db.commit()

    def disable_mfa(self, user_id: UUID, password: str):
        user = self.db.query(User).filter(User.id == user_id).first()
        if not verify_password(password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Invalid password")
        user.mfa_enabled = False
        user.mfa_secret = None
        self.db.commit()

    def _log_security_event(self, event_type: str, user_id=None, request=None,
                             severity="info", meta_data=None, is_threat=False):
        try:
            log = SecurityLog(
                event_type=event_type,
                user_id=user_id,
                ip_address=request.client.host if request and request.client else None,
                user_agent=request.headers.get("user-agent") if request else None,
                severity=severity,
                is_threat=is_threat,
                meta_data=meta_data,
            )
            self.db.add(log)
            self.db.commit()
        except Exception as e:
            logger.error(f"Failed to log security event: {e}")
