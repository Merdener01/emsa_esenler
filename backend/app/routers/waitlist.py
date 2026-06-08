from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Waitlist

router = APIRouter()


class WaitlistRequest(BaseModel):
    email: str
    career_key: str


@router.post("")
async def join_waitlist(body: WaitlistRequest, db: AsyncSession = Depends(get_db)):
    email = body.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=422, detail="Geçersiz e-posta adresi.")

    from sqlalchemy import select
    existing = await db.execute(
        select(Waitlist).where(
            Waitlist.email == email,
            Waitlist.career_key == body.career_key,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Bu e-posta zaten kayıtlı.")

    db.add(Waitlist(email=email, career_key=body.career_key))
    await db.commit()
    return {"success": True}
