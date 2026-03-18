"""
Admin router for Master Access Control.
Allows user management and global data oversight.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func
from app.database import get_db
from app.dependencies import get_current_master
from app.models import User, NetWorthSnapshot
from app.schemas import UserOut
from app.routers.dashboard import generate_user_summary
from typing import List

router = APIRouter(prefix="/admin", tags=["Admin"])

@router.get("/users", response_model=List[UserOut])
async def list_users(
    db: AsyncSession = Depends(get_db),
    master: User = Depends(get_current_master),
):
    """List all registered users."""
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return result.scalars().all()

@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    master: User = Depends(get_current_master),
):
    """Delete a user and all their data (cascaded)."""
    if user_id == master.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_MESSAGE,
            detail="Cannot delete your own master account"
        )
    
    user_to_delete = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user_to_delete:
        raise HTTPException(status_code=404, detail="User not found")
        
    await db.execute(delete(User).where(User.id == user_id))
    await db.commit()
    return None

@router.get("/users/{user_id}/summary")
async def get_user_summary(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    master: User = Depends(get_current_master),
):
    """Get full dashboard summary and asset breakdown for a specific user."""
    # Ensure user exists
    user_exists = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user_exists:
        raise HTTPException(status_code=404, detail="User not found")
        
    summary = await generate_user_summary(user_id, db)
    return summary
