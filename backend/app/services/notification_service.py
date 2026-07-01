from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.models.notification import Notification, NotificationType
from app.models.user import User


class NotificationService:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        title: str,
        message: str,
        notif_type: NotificationType,
        user_id: Optional[UUID] = None,
        data: Optional[dict] = None,
    ) -> Notification:
        notif = Notification(
            user_id=user_id,
            type=notif_type,
            title=title,
            message=message,
            data=data,
        )
        self.db.add(notif)
        self.db.commit()
        self.db.refresh(notif)
        return notif

    def broadcast(self, title: str, message: str, notif_type: NotificationType, data: Optional[dict] = None):
        """Send notification to all active users."""
        users = self.db.query(User).filter(User.is_active == True, User.notifications_enabled == True).all()
        for user in users:
            notif = Notification(
                user_id=user.id,
                type=notif_type,
                title=title,
                message=message,
                data=data,
            )
            self.db.add(notif)
        self.db.commit()

    def get_user_notifications(
        self,
        user_id: UUID,
        unread_only: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        query = self.db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.is_deleted == False,
        )
        if unread_only:
            query = query.filter(Notification.is_read == False)

        total = query.count()
        items = query.order_by(desc(Notification.created_at)).offset((page - 1) * page_size).limit(page_size).all()
        unread_count = self.db.query(func.count(Notification.id)).filter(
            Notification.user_id == user_id,
            Notification.is_read == False,
            Notification.is_deleted == False,
        ).scalar()

        return {
            "items": items,
            "total": total,
            "unread_count": unread_count,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
        }

    def mark_read(self, notification_id: UUID, user_id: UUID):
        notif = self.db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        ).first()
        if notif:
            notif.is_read = True
            notif.read_at = datetime.utcnow()
            self.db.commit()

    def mark_all_read(self, user_id: UUID):
        self.db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.is_read == False,
        ).update({"is_read": True, "read_at": datetime.utcnow()})
        self.db.commit()

    def delete_notification(self, notification_id: UUID, user_id: UUID):
        notif = self.db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        ).first()
        if notif:
            notif.is_deleted = True
            self.db.commit()

    def get_global_notifications(self, page: int = 1, page_size: int = 20) -> dict:
        query = self.db.query(Notification).filter(
            Notification.user_id == None,
            Notification.is_deleted == False,
        )
        total = query.count()
        items = query.order_by(desc(Notification.created_at)).offset((page - 1) * page_size).limit(page_size).all()
        return {"items": items, "total": total, "page": page, "page_size": page_size,
                "total_pages": (total + page_size - 1) // page_size}
