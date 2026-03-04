from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.core.config import settings
from api.core.database import get_db

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Verify Supabase-issued JWT, return decoded payload."""
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
        )
        user_id: str = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")
        return {
            "user_id": user_id,
            "email": payload.get("email"),
            "app_metadata": payload.get("app_metadata", {}),
        }
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_employee(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Resolve the authenticated Supabase user to an Employee record."""
    from api.models.hr.employee import Employee
    result = await db.execute(
        select(Employee).where(Employee.user_id == current_user["user_id"])
    )
    employee = result.scalar_one_or_none()
    if not employee:
        raise HTTPException(
            status_code=404,
            detail="No employee profile linked to this account. Contact HR.",
        )
    return employee


def require_roles(*roles: str):
    """Dependency factory: restrict route to specific roles."""
    async def checker(employee=Depends(get_current_employee)):
        if employee.role not in roles:
            raise HTTPException(
                status_code=403,
                detail=f"Access denied. Required roles: {list(roles)}",
            )
        return employee
    return checker


# Shorthand guards
require_hr_admin   = require_roles("hr_admin", "super_admin")
require_manager    = require_roles("manager", "hr_admin", "super_admin")
require_any        = get_current_employee  # any authenticated employee
