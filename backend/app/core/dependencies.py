from typing import Optional
from uuid import UUID
import logging

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.session import get_db
from app.models.notification import AuditLog
from app.models.user import User, UserRole

logger = logging.getLogger(__name__)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login", auto_error=False)
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user_from_token(
    token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception

    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise credentials_exception

    user_id = payload.get("sub")
    if not user_id:
        raise credentials_exception

    user = db.query(User).filter(
        User.id == UUID(user_id),
        User.is_deleted == False,
        User.is_active == True,
    ).first()

    if not user:
        raise credentials_exception

    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user_from_token),
) -> User:
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


def get_current_verified_user(
    current_user: User = Depends(get_current_active_user),
) -> User:
    if not current_user.is_verified:
        raise HTTPException(
            status_code=403, detail="Email not verified. Please verify your email first.")
    return current_user


class RoleChecker:
    def __init__(self, allowed_roles: list):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {[r.value for r in self.allowed_roles]}",
            )
        return current_user


require_admin = RoleChecker([UserRole.ADMIN])
require_hr = RoleChecker(
    [UserRole.ADMIN, UserRole.HR_MANAGER, UserRole.HR_ANALYST])
require_hr_manager = RoleChecker([UserRole.ADMIN, UserRole.HR_MANAGER])
require_manager = RoleChecker(
    [UserRole.ADMIN, UserRole.HR_MANAGER, UserRole.DEPARTMENT_MANAGER])
require_any = RoleChecker([UserRole.ADMIN, UserRole.HR_MANAGER, UserRole.HR_ANALYST,
                           UserRole.DEPARTMENT_MANAGER, UserRole.VIEWER])


def log_audit(
    db: Session,
    user_id: Optional[UUID],
    action: str,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    description: Optional[str] = None,
    ip_address: Optional[str] = None,
    old_values: Optional[dict] = None,
    new_values: Optional[dict] = None,
    severity: str = "info",
    request: Optional[Request] = None,
):
    try:
        ip = ip_address
        user_agent = None

        if request:
            ip = ip or (request.client.host if request.client else None)
            user_agent = request.headers.get("user-agent")

        log_entry = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id else None,
            description=description,
            ip_address=ip,
            user_agent=user_agent,
            old_values=old_values,
            new_values=new_values,
            severity=severity,
        )

        db.add(log_entry)
        db.flush()

    except Exception:
        logger.exception("Failed to write audit log")
