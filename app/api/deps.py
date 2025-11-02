from fastapi import Depends, HTTPException, status
from jose import JWTError, jwt
from app.core.config import settings


def get_current_admin(token: str = Depends(lambda: None)):
    """
    Placeholder dependency for admin authentication. Replace with a real OAuth/JWT flow.

    For now this is a stub. In production, read Authorization header and verify token.
    """
    # TODO: implement reading Authorization header and verifying JWT
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not implemented")
