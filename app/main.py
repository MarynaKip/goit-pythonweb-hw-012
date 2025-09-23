from fastapi import FastAPI, Depends, HTTPException, Query, Request, APIRouter
from fastapi.middleware.cors import CORSMiddleware

from slowapi import Limiter
from slowapi.util import get_remote_address

from sqlalchemy.orm import Session
from typing import List, Optional

from app import models, schemas, crud
from app.auth import get_current_user, require_admin
from app.database import SessionLocal, engine, Base
from app.models import User
from app.routers import auth
from app.services.redis_service import get_cached_user, cache_user

router = APIRouter()

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Contacts API", version="1.0")
app.include_router(auth.router, prefix="/auth", tags=["auth"])

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/contacts/", response_model=schemas.ContactOut, status_code=201)
def create_contact(contact: schemas.ContactCreate, db: Session = Depends(get_db), current_user:  models.User = Depends(get_current_user)):
    """
    Create a new contact for the current user.

    Args:
        contact (ContactCreate): Contact details (first name, last name, email, phone, birthday, etc.).
        db (Session, optional): SQLAlchemy session dependency.
        current_user (User, optional): Current authenticated user.

    Returns:
        ContactOut: Newly created contact object.

    Raises:
        HTTPException:
            - 400 if a contact with the same email already exists for this user.
    """
    if db.query(models.Contact).filter(
        models.Contact.email == contact.email,
        models.Contact.user_id == current_user.id
    ).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    return crud.create_contact(db, contact, current_user.id)

@app.get("/contacts/", response_model=List[schemas.ContactOut])
def list_contacts(skip: int = 0, limit: int = 100,
                  first_name: Optional[str] = Query(None),
                  last_name: Optional[str] = Query(None),
                  email: Optional[str] = Query(None),
                  db: Session = Depends(get_db),
                  current_user: User = Depends(get_current_user)):
    """
    Retrieve a list of contacts for the current user.

    Args:
        skip (int, optional): Number of records to skip. Default is 0.
        limit (int, optional): Maximum number of records to return. Default is 100.
        first_name (str, optional): Filter contacts by first name.
        last_name (str, optional): Filter contacts by last name.
        email (str, optional): Filter contacts by email.
        db (Session, optional): SQLAlchemy session dependency.
        current_user (User, optional): Current authenticated user.

    Returns:
        List[ContactOut]: List of contacts.
    """
    contacts = db.query(models.Contact).filter(
        models.Contact.user_id == current_user.id
    ).all()
    return contacts

@app.get("/contacts/{contact_id}", response_model=schemas.ContactOut)
def get_contact(contact_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Retrieve a specific contact by ID.

    Args:
        contact_id (int): ID of the contact to retrieve.
        db (Session, optional): SQLAlchemy session dependency.
        current_user (User, optional): Current authenticated user.

    Returns:
        ContactOut: Contact object.

    Raises:
        HTTPException:
            - 404 if the contact is not found or does not belong to the current user.
    """
    contact = db.query(models.Contact).filter(
        models.Contact.id == contact_id,
        models.Contact.user_id == current_user.id
    ).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact

@app.put("/contacts/{contact_id}", response_model=schemas.ContactOut)
def update_contact(contact_id: int, contact_in: schemas.ContactUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Update an existing contact.

    Args:
        contact_id (int): ID of the contact to update.
        contact_in (ContactUpdate): Updated contact data.
        db (Session, optional): SQLAlchemy session dependency.
        current_user (User, optional): Current authenticated user.

    Returns:
        ContactOut: Updated contact object.

    Raises:
        HTTPException:
            - 404 if the contact is not found or does not belong to the current user.
    """
    contact = db.query(models.Contact).filter(
        models.Contact.id == contact_id,
        models.Contact.user_id == current_user.id
    ).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    for key, value in contact_in.dict(exclude_unset=True).items():
        setattr(contact, key, value)

    db.commit()
    db.refresh(contact)
    return contact

@app.delete("/contacts/{contact_id}", status_code=204)
def delete_contact(contact_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Delete a contact by ID.

    Args:
        contact_id (int): ID of the contact to delete.
        db (Session, optional): SQLAlchemy session dependency.
        current_user (User, optional): Current authenticated user.

    Returns:
        None

    Raises:
        HTTPException:
            - 404 if the contact is not found or does not belong to the current user.
    """
    contact = db.query(models.Contact).filter(
        models.Contact.id == contact_id,
        models.Contact.user_id == current_user.id
    ).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    db.delete(contact)
    db.commit()
    return

@app.get("/contacts/upcoming_birthdays", response_model=List[schemas.ContactBirthday])
def get_upcoming_birthdays(days: int = Query(7, ge=1, le=365), db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """
    Retrieve upcoming birthdays within a specified number of days.

    Args:
        days (int, optional): Number of days to check for upcoming birthdays (1–365). Default is 7.
        db (Session, optional): SQLAlchemy session dependency.
        current_user (User, optional): Current authenticated user.

    Returns:
        List[ContactBirthday]: List of contacts with upcoming birthdays.
    """
    items = crud.upcoming_birthdays(db, days, current_user.id)
    return [{"contact": it["contact"], "days_until": it["days_until"], "next_birthday": it["next_birthday"]} for it in items]


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    response = await call_next(request)
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/me")
@limiter.limit("5/minute")
def read_users_me(request: Request, current_user: models.User = Depends(get_current_user)):
    """
    Retrieve the currently authenticated user's information.

    This endpoint is rate-limited to 5 requests per minute per client.

    Args:
        request (Request): The incoming FastAPI request.
        current_user (models.User): The authenticated user dependency.

    Returns:
        models.User: The current authenticated user's database model.
    """
    cached = get_cached_user(current_user.id)
    if cached:
        return {"source": "redis", "user": cached}
    user_data = {
        "id": current_user.id,
        "email": current_user.email,
        "role": current_user.role,
    }
    cache_user(current_user.id, user_data, ttl=60)
    return {"source": "db", "user": user_data}

@app.get("/admin-only")
def admin_area(user: User = Depends(require_admin)):
    """
    Access the admin-only area.

    This endpoint is restricted to users with the "admin" role. Access is enforced
    by the `require_admin` dependency.

    Args:
        user (User): The authenticated admin user dependency.

    Returns:
        dict: A welcome message for admin users.
    """
    return {"msg": "Welcome admin!"}

