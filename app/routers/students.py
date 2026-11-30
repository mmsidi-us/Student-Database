from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.students import Student
from app.schemas.students import StudentCreate, StudentPatch, StudentResponse, StudentUpdate

router = APIRouter(prefix="/students", tags=["students"])


def get_student_or_404(db: Session, student_id: int) -> Student:
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with id {student_id} not found",
        )
    return student


def _ensure_email_available(db: Session, email: str, exclude_student_id: int | None = None) -> str:
    normalized_email = email.strip().lower()
    stmt = select(Student).where(Student.email == normalized_email)
    if exclude_student_id is not None:
        stmt = stmt.where(Student.id != exclude_student_id)
    if db.scalar(stmt):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{normalized_email}' is already registered",
        )
    return normalized_email


@router.post("", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
def create_student(payload: StudentCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    data["email"] = _ensure_email_available(db, data["email"])
    student = Student(**data)
    db.add(student)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{data['email']}' is already registered",
        )
    db.refresh(student)
    return student


@router.get("", response_model=list[StudentResponse])
def list_students(
    major: str | None = Query(default=None),
    min_gpa: float | None = Query(default=None, ge=0.0, le=4.0),
    grade_level: str | None = Query(default=None),
    is_enrolled: bool | None = Query(default=None),
    db: Session = Depends(get_db),
):
    stmt = select(Student)
    if major is not None:
        stmt = stmt.where(Student.major.is_not(None), Student.major.ilike(f"%{major.strip()}%"))
    if min_gpa is not None:
        stmt = stmt.where(Student.gpa.is_not(None), Student.gpa >= min_gpa)
    if grade_level is not None:
        stmt = stmt.where(Student.grade_level == grade_level)
    if is_enrolled is not None:
        stmt = stmt.where(Student.is_enrolled == is_enrolled)
    return db.scalars(stmt).all()


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(student_id: int, db: Session = Depends(get_db)):
    return get_student_or_404(db, student_id)


@router.put("/{student_id}", response_model=StudentResponse)
def replace_student(student_id: int, payload: StudentUpdate, db: Session = Depends(get_db)):
    student = get_student_or_404(db, student_id)
    data = payload.model_dump()
    data["email"] = _ensure_email_available(db, data["email"], exclude_student_id=student_id)

    for field, value in data.items():
        setattr(student, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{data['email']}' is already registered",
        )
    db.refresh(student)
    return student


@router.patch("/{student_id}", response_model=StudentResponse)
def patch_student(student_id: int, payload: StudentPatch, db: Session = Depends(get_db)):
    student = get_student_or_404(db, student_id)
    updates = payload.model_dump(exclude_unset=True)

    if "email" in updates and updates["email"] is not None:
        updates["email"] = _ensure_email_available(db, updates["email"], exclude_student_id=student_id)

    for field, value in updates.items():
        setattr(student, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )
    db.refresh(student)
    return student


@router.delete("/{student_id}")
def delete_student(student_id: int, db: Session = Depends(get_db)):
    student = get_student_or_404(db, student_id)
    db.delete(student)
    db.commit()
    return {"message": f"Student {student_id} deleted successfully"}
