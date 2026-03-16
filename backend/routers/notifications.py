from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from models import Notification, User
from schemas import GenericMessage, NotificationOut


router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=list[NotificationOut])
def list_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[NotificationOut]:
    return db.query(Notification).filter(Notification.user_id == current_user.id).order_by(Notification.created_at.desc()).all()


@router.put("/{notification_id}/read", response_model=GenericMessage)
def mark_read(notification_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> GenericMessage:
    notification = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == current_user.id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification.is_read = True
    db.commit()
    return GenericMessage(message="Notification marked as read")


@router.put("/read-all", response_model=GenericMessage)
def mark_all_read(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> GenericMessage:
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read.is_(False)).update({"is_read": True})
    db.commit()
    return GenericMessage(message="All notifications marked as read")
