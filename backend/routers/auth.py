from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session

from auth import create_access_token, get_current_user, hash_password, verify_password
from database import get_db
from models import AuditLog, User
from schemas import ChangePasswordRequest, DeleteAccountRequest, GenericMessage, TokenResponse, UserCreate, UserLogin, UserOut, UserUpdate


router = APIRouter(prefix="/auth", tags=["Auth"])


def add_audit_log(db: Session, user_id: int | None, action: str, details: str, ip_address: str) -> None:
    db.add(AuditLog(user_id=user_id, action=action, details=details, ip_address=ip_address))
    db.commit()


@router.post("/register", response_model=TokenResponse)
def register(payload: UserCreate, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    existing = db.query(User).filter(or_(User.email == payload.email, User.mobile_number == payload.mobile_number)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email or mobile number already registered")

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        mobile_number=payload.mobile_number,
        pan_number=payload.pan_number,
        hashed_password=hash_password(payload.password),
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    add_audit_log(db, user.id, "register", "New Indian banking user registered", request.client.host if request.client else "unknown")
    token = create_access_token({"sub": user.email, "role": user.role})
    return TokenResponse(access_token=token, user=user)


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(User).filter(or_(User.email == payload.identity, User.mobile_number == payload.identity)).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid login credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account is deactivated")
    add_audit_log(db, user.id, "login", "User logged in", request.client.host if request.client else "unknown")
    token = create_access_token({"sub": user.email, "role": user.role})
    return TokenResponse(access_token=token, user=user)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> UserOut:
    return current_user


@router.put("/profile", response_model=UserOut)
def update_profile(payload: UserUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> UserOut:
    existing = db.query(User).filter(
        or_(User.email == payload.email, User.mobile_number == payload.mobile_number),
        User.id != current_user.id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email or mobile number already in use")
    current_user.full_name = payload.full_name
    current_user.email = payload.email
    current_user.mobile_number = payload.mobile_number
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/change-password", response_model=GenericMessage)
def change_password(payload: ChangePasswordRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> GenericMessage:
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    return GenericMessage(message="Password updated successfully")


@router.delete("/delete-account", response_model=GenericMessage)
def delete_account(payload: DeleteAccountRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> GenericMessage:
    if not verify_password(payload.password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Password is incorrect")
    db.delete(current_user)
    db.commit()
    return GenericMessage(message="Account deleted successfully")
