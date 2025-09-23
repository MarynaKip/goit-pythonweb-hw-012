from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm
from fastapi_mail import FastMail, MessageSchema
from jose import jwt
from datetime import datetime, timedelta

from app.config import settings
from app import models, schemas
from app.auth import get_password_hash, verify_password, create_access_token, get_db, get_current_user
import cloudinary.uploader
from app.config import mail_config


router = APIRouter()

RESET_SECRET = "reset-secret"
RESET_ALGORITHM = "HS256"

@router.post("/request-password-reset")
async def request_reset(email: str, db: Session = Depends(get_db)):
    """
    Initiate a password reset request for a user.

    This endpoint generates a temporary JWT reset token if the user exists,
    sends it via email with a reset link, and always responds with a generic
    message to avoid leaking whether the email is registered.

    Args:
        email (str): The email address of the user requesting a password reset.
        db (Session): SQLAlchemy database session dependency.

    Returns:
        dict: A message indicating that if the email exists, a reset link has been sent.
    """
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        return {"msg": "If the email exists, a reset link has been sent."}

    token = jwt.encode(
        {"sub": email, "exp": datetime.utcnow() + timedelta(minutes=30)},
        RESET_SECRET,
        algorithm=RESET_ALGORITHM
    )
    link = f"http://localhost:8000/auth/reset-password?token={token}"
    message = MessageSchema(
        subject="Password reset",
        recipients=[email],
        body=f"Click here: {link}",
        subtype="plain"
    )
    try:
        fm = FastMail(mail_config)
        await fm.send_message(message)
    except Exception as e:
        print("Mail error:", e)
        raise
    return {"msg": "If the email exists, a reset link has been sent."}

@router.post("/reset-password")
def reset_password(token: str, new_password: str, db: Session = Depends(get_db)):
    """
    Reset a user's password using a valid reset token.

    This endpoint decodes the provided reset token, verifies the user exists,
    and updates the stored hashed password.

    Args:
        token (str): JWT reset token received from the password reset email.
        new_password (str): The new password to set for the user.
        db (Session): SQLAlchemy database session dependency.

    Raises:
        HTTPException: 400 if the token is invalid.
        HTTPException: 404 if no user is found for the token's email.

    Returns:
        dict: A message confirming that the password has been updated.
    """
    try:
        payload = jwt.decode(token, RESET_SECRET, algorithms=[RESET_ALGORITHM])
        email = payload.get("sub")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid token")

    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.hashed_password = get_password_hash(new_password)
    db.add(user)
    db.commit()
    return {"msg": "Password updated"}

@router.post("/register", response_model=schemas.UserOut, status_code=201)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user.

    Creates a new user account with the given email and password.
    The password is hashed before storing in the database.

    Args:
        user (UserCreate): User registration data (email, password).
        db (Session, optional): SQLAlchemy session dependency.

    Returns:
        UserOut: Newly created user information (without password).

    Raises:
        HTTPException: 
            - 409 if email already exists.
    """
    if db.query(models.User).filter(models.User.email == user.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    hashed_pw = get_password_hash(user.password)
    new_user = models.User(email=user.email, hashed_password=hashed_pw)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    Authenticate a user and return a JWT access token.

    Args:
        form_data (OAuth2PasswordRequestForm): Form data containing username (email) and password.
        db (Session, optional): SQLAlchemy session dependency.

    Returns:
        Token: Access token and token type.

    Raises:
        HTTPException:
            - 401 if credentials are invalid.
    """
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access_token = create_access_token(user.id)
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/avatar")
def upload_avatar(file: UploadFile = File(...), current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Upload an avatar for the current user.

    The file is uploaded to Cloudinary, and the avatar URL is saved in the database.

    Args:
        file (UploadFile): Image file to upload.
        current_user (User, optional): Current authenticated user.
        db (Session, optional): SQLAlchemy session dependency.

    Returns:
        dict: Uploaded avatar URL.
    """
    result = cloudinary.uploader.upload(file.file, folder="avatars")
    current_user.avatar_url = result.get("secure_url")
    db.add(current_user)
    db.commit()
    return {"avatar_url": current_user.avatar_url}
