"""Sign-in for the web app. Returns a signed token the browser sends as Authorization: Bearer."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import create_token
from app.core.passwords import verify_password
from app.models.user import User
from app.routes.deps import get_session
from app.schemas.auth import LoginRequest, LoginResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse, summary="Sign in with email and password")
async def login(
    body: LoginRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> LoginResponse:
    settings = request.app.state.settings
    if not settings.session_secret:
        raise HTTPException(status_code=503, detail="SESSION_SECRET is not configured on the backend")
    user = await session.scalar(select(User).where(User.email == body.email.strip().lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_token(settings.session_secret, user.id, user.role, settings.session_ttl_minutes)
    return LoginResponse(token=token, user=UserOut(id=user.id, email=user.email, name=user.name, role=user.role))
