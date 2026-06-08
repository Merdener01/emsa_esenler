"""
User routes — pseudonymous session management.
For MVP: simple pseudonym-based login (no passwords/OAuth).
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User, UserBadge

router = APIRouter()


class LoginRequest(BaseModel):
    pseudonym: str
    lang: str = "tr"


class UserOut(BaseModel):
    id: str
    pseudonym: str
    lang: str


class BadgeOut(BaseModel):
    badge: str
    awarded_at: str


@router.post("/login", response_model=UserOut)
async def login_or_create(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Get or create a user by pseudonym."""
    result = await db.execute(select(User).where(User.pseudonym == body.pseudonym))
    user = result.scalar_one_or_none()
    if not user:
        user = User(pseudonym=body.pseudonym, lang=body.lang)
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return UserOut(id=str(user.id), pseudonym=user.pseudonym, lang=user.lang)


@router.get("/me/badges", response_model=list[BadgeOut])
async def my_badges(pseudonym: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.pseudonym == pseudonym))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    badges_result = await db.execute(
        select(UserBadge).where(UserBadge.user_id == user.id)
    )
    badges = badges_result.scalars().all()
    return [BadgeOut(badge=b.badge, awarded_at=b.awarded_at.isoformat()) for b in badges]
