from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.user import User
from app.models.credential import SSHCredential
from app.schemas.service import SSHCredentialCreate, SSHCredentialUpdate, SSHCredentialResponse
from app.core.security import get_current_user, require_can_edit, encrypt_data

router = APIRouter()

@router.get("", response_model=List[SSHCredentialResponse])
async def list_credentials(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SSHCredential))
    return result.scalars().all()

@router.post("", response_model=SSHCredentialResponse)
async def create_credential(credential_data: SSHCredentialCreate, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    credential = SSHCredential(
        name=credential_data.name, description=credential_data.description, username=credential_data.username,
        private_key=encrypt_data(credential_data.private_key),
        passphrase=encrypt_data(credential_data.passphrase) if credential_data.passphrase else None,
        sudo_password=encrypt_data(credential_data.sudo_password) if credential_data.sudo_password else None
    )
    db.add(credential)
    await db.commit()
    await db.refresh(credential)
    return credential

@router.get("/{credential_id}", response_model=SSHCredentialResponse)
async def get_credential(credential_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SSHCredential).where(SSHCredential.id == credential_id))
    credential = result.scalar_one_or_none()
    if not credential:
        raise HTTPException(status_code=404, detail="凭证不存在")
    return credential

@router.put("/{credential_id}", response_model=SSHCredentialResponse)
async def update_credential(credential_id: int, credential_data: SSHCredentialUpdate, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SSHCredential).where(SSHCredential.id == credential_id))
    credential = result.scalar_one_or_none()
    if not credential:
        raise HTTPException(status_code=404, detail="凭证不存在")
    update_data = credential_data.model_dump(exclude_unset=True)
    if "private_key" in update_data and update_data["private_key"]:
        update_data["private_key"] = encrypt_data(update_data["private_key"])
    if "passphrase" in update_data and update_data["passphrase"]:
        update_data["passphrase"] = encrypt_data(update_data["passphrase"])
    if "sudo_password" in update_data and update_data["sudo_password"]:
        update_data["sudo_password"] = encrypt_data(update_data["sudo_password"])
    for field, value in update_data.items():
        setattr(credential, field, value)
    await db.commit()
    await db.refresh(credential)
    return credential

@router.delete("/{credential_id}")
async def delete_credential(credential_id: int, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SSHCredential).where(SSHCredential.id == credential_id))
    credential = result.scalar_one_or_none()
    if not credential:
        raise HTTPException(status_code=404, detail="凭证不存在")
    await db.delete(credential)
    await db.commit()
    return {"message": "删除成功"}
