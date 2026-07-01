from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID

from app.db.session import get_db
from app.services.auth_service import AuthService
from app.schemas.user import (
    UserCreate, LoginRequest, TokenResponse, RefreshTokenRequest,
    ForgotPasswordRequest, ResetPasswordRequest, EmailVerificationRequest,
    UserResponse, UserPasswordChange, MFASetupResponse, MFAVerifyRequest, SessionResponse,
)
from app.core.dependencies import get_current_active_user, log_audit
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=UserResponse, status_code=201)
def signup(
    user_data: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    service = AuthService(db)
    user = service.register_user(user_data, request)
    log_audit(db, user.id, "USER_SIGNUP", "user", str(user.id), f"User {user.email} registered", request=request)
    return user


@router.post("/login", response_model=TokenResponse)
def login(
    login_data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    service = AuthService(db)
    return service.login(login_data, request)


@router.post("/logout")
def logout(
    body: RefreshTokenRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    AuthService(db).logout(body.refresh_token, current_user.id)
    return {"message": "Logged out successfully"}


@router.post("/logout-all")
def logout_all(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    AuthService(db).logout_all_sessions(current_user.id)
    return {"message": "All sessions revoked"}


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
    body: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    return AuthService(db).refresh_access_token(body.refresh_token)


@router.post("/verify-email")
def verify_email(
    body: EmailVerificationRequest,
    db: Session = Depends(get_db),
):
    AuthService(db).verify_email(body.token)
    return {"message": "Email verified successfully"}


@router.post("/forgot-password")
def forgot_password(
    body: ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    AuthService(db).forgot_password(body.email)
    return {"message": "If that email exists, a reset link has been sent"}


@router.post("/reset-password")
def reset_password(
    body: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    AuthService(db).reset_password(body.token, body.new_password)
    return {"message": "Password reset successfully"}


@router.post("/change-password")
def change_password(
    body: UserPasswordChange,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    from app.core.security import verify_password, get_password_hash, check_password_strength
    if not verify_password(body.current_password, current_user.hashed_password):
        raise HTTPException(400, "Current password is incorrect")
    strength = check_password_strength(body.new_password)
    if not strength["valid"]:
        raise HTTPException(400, "; ".join(strength["issues"]))
    current_user.hashed_password = get_password_hash(body.new_password)
    db.commit()
    log_audit(db, current_user.id, "PASSWORD_CHANGED", "user", str(current_user.id))
    return {"message": "Password changed successfully"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_active_user)):
    return current_user


@router.get("/sessions", response_model=list[SessionResponse])
def get_sessions(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return AuthService(db).get_user_sessions(current_user.id)


@router.delete("/sessions/{session_id}")
def revoke_session(
    session_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    AuthService(db).revoke_session(session_id, current_user.id)
    return {"message": "Session revoked"}


@router.post("/mfa/setup", response_model=MFASetupResponse)
def setup_mfa(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return AuthService(db).setup_mfa(current_user.id)


@router.post("/mfa/enable")
def enable_mfa(
    body: MFAVerifyRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    AuthService(db).enable_mfa(current_user.id, body.token)
    return {"message": "MFA enabled successfully"}


@router.post("/mfa/disable")
def disable_mfa(
    body: UserPasswordChange,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    AuthService(db).disable_mfa(current_user.id, body.current_password)
    return {"message": "MFA disabled"}
