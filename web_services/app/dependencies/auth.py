from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# Make authentication optional in the specs but require oauth2 if provided.
security = HTTPBearer(auto_error=False)


async def authenticate(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """Authentication."""
