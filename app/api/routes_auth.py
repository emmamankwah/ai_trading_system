"""Authentication, CSRF rotation, step-up reauth, and WS ticket routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from typing import Literal

from app.api.auth import (
    OTP_RESEND_COOLDOWN_SECONDS,
    OTP_TTL_SECONDS,
    SESSION_COOKIE_NAME,
    AuthService,
    SessionRecord,
    get_current_session,
    require_csrf,
)
from app.api.mailer import MailDeliveryError, MailPurpose, OtpMailer
from app.domain.api_models import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    ReauthRequest,
    ResendOtpRequest,
    ResendOtpResponse,
    ResetPasswordRequest,
    ResetPasswordResponse,
    SessionInfoResponse,
    SignupRequest,
    SignupResponse,
    VerifyOtpRequest,
    VerifyOtpResponse,
    WsTicketRequest,
    WsTicketResponse,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _set_session_cookie(response: Response, request: Request, session_id: str) -> None:
    settings = request.app.state.settings
    secure = settings.app_env != "local_dev"
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_id,
        httponly=True,
        secure=secure,
        samesite="strict",
        path="/",
    )


@router.post("/login", response_model=SessionInfoResponse)
async def login(body: LoginRequest, request: Request, response: Response) -> SessionInfoResponse:
    auth_service: AuthService = request.app.state.auth_service
    user = await auth_service.aauthenticate(body.username, body.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    session = await auth_service.acreate_session(user)
    _set_session_cookie(response, request, session.session_id)
    return SessionInfoResponse(
        user_id=user.user_id,
        username=user.username,
        role=user.role,
        session_expires_at_utc=session.expires_at_utc,
        reauth_valid_until_utc=session.reauth_valid_until_utc,
        csrf_token=session.csrf_token,
    )


@router.get("/me", response_model=SessionInfoResponse)
def me(session: SessionRecord = Depends(get_current_session)) -> SessionInfoResponse:  # noqa: B008
    return SessionInfoResponse(
        user_id=session.user.user_id,
        username=session.user.username,
        role=session.user.role,
        session_expires_at_utc=session.expires_at_utc,
        reauth_valid_until_utc=session.reauth_valid_until_utc,
        csrf_token=session.csrf_token,
    )


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    session: SessionRecord = Depends(require_csrf),  # noqa: B008
) -> dict[str, str]:
    auth_service: AuthService = request.app.state.auth_service
    await auth_service.arevoke_session(session.session_id)
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return {"status": "logged_out"}


@router.post("/reauth", response_model=SessionInfoResponse)
async def reauth(
    body: ReauthRequest,
    request: Request,
    session: SessionRecord = Depends(require_csrf),  # noqa: B008
) -> SessionInfoResponse:
    auth_service: AuthService = request.app.state.auth_service
    valid_until = await auth_service.agrant_stepup_reauth(session, body.password)
    return SessionInfoResponse(
        user_id=session.user.user_id,
        username=session.user.username,
        role=session.user.role,
        session_expires_at_utc=session.expires_at_utc,
        reauth_valid_until_utc=valid_until,
        csrf_token=session.csrf_token,
    )


@router.post("/ws-ticket", response_model=WsTicketResponse)
def issue_ws_ticket(
    body: WsTicketRequest,
    request: Request,
    session: SessionRecord = Depends(require_csrf),  # noqa: B008
) -> WsTicketResponse:
    auth_service: AuthService = request.app.state.auth_service
    ticket_rec = auth_service.mint_ws_ticket(session.user, body.channel)
    return WsTicketResponse(ticket=ticket_rec.ticket, expires_at_utc=ticket_rec.expires_at_utc)


def _preview_otp(request: Request, code: str | None) -> str | None:
    if code is None:
        return None
    settings = request.app.state.settings
    return code if settings.app_env == "local_dev" else None


async def _dispatch_otp(
    request: Request,
    *,
    code: str | None,
    recipient_email: str | None,
    purpose: MailPurpose,
) -> tuple[Literal["email", "local_dev_preview"], str | None]:
    mailer: OtpMailer = request.app.state.otp_mailer
    if mailer.is_smtp_enabled:
        if code is not None and recipient_email is not None:
            try:
                await mailer.send_otp(
                    to_email=recipient_email,
                    code=code,
                    purpose=purpose,
                    expires_minutes=OTP_TTL_SECONDS // 60,
                )
            except MailDeliveryError as exc:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Unable to send verification email via SMTP. Check SMTP settings.",
                ) from exc
        return "email", None
    return "local_dev_preview", _preview_otp(request, code)


@router.post("/signup", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
async def signup(body: SignupRequest, request: Request) -> SignupResponse:
    auth_service: AuthService = request.app.state.auth_service
    challenge, code, user, recipient_email = await auth_service.ainitiate_signup(
        username=body.username,
        email=body.email,
        full_name=body.full_name,
        password=body.password,
        accepted_demo_terms=body.accepted_demo_terms,
    )
    delivery_channel, preview = await _dispatch_otp(
        request, code=code, recipient_email=recipient_email, purpose="signup"
    )
    request.app.state.audit_log.append(
        actor_zone="api",
        actor_id=user.username,
        event_type="auth.signup.initiated",
        entity_type="auth",
        entity_id=user.user_id,
        payload={
            "role": user.role.value,
            "masked_email": challenge.masked_email,
            "delivery_channel": delivery_channel,
        },
    )
    return SignupResponse(
        challenge_id=challenge.challenge_id,
        masked_email=challenge.masked_email,
        expires_in_seconds=OTP_TTL_SECONDS,
        resend_cooldown_seconds=OTP_RESEND_COOLDOWN_SECONDS,
        delivery_channel=delivery_channel,
        dev_otp_preview=preview,
    )


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
async def forgot_password(body: ForgotPasswordRequest, request: Request) -> ForgotPasswordResponse:
    auth_service: AuthService = request.app.state.auth_service
    challenge, code, recipient_email = await auth_service.ainitiate_password_reset(body.identifier)
    delivery_channel, preview = await _dispatch_otp(
        request, code=code, recipient_email=recipient_email, purpose="password_reset"
    )
    request.app.state.audit_log.append(
        actor_zone="api",
        actor_id="anonymous",
        event_type="auth.password_reset.requested",
        entity_type="auth",
        entity_id=challenge.challenge_id,
        payload={
            "masked_email": challenge.masked_email,
            "delivery_channel": delivery_channel,
        },
    )
    return ForgotPasswordResponse(
        message="If an account matches, a 6-digit verification code has been issued.",
        challenge_id=challenge.challenge_id,
        masked_email=challenge.masked_email,
        expires_in_seconds=OTP_TTL_SECONDS,
        resend_cooldown_seconds=OTP_RESEND_COOLDOWN_SECONDS,
        delivery_channel=delivery_channel,
        dev_otp_preview=preview,
    )


@router.post("/otp/verify", response_model=VerifyOtpResponse)
async def verify_otp(
    body: VerifyOtpRequest, request: Request, response: Response
) -> VerifyOtpResponse:
    auth_service: AuthService = request.app.state.auth_service
    challenge, user, reset_token = await auth_service.averify_otp(body.challenge_id, body.code)
    actor = user.username if user is not None else "anonymous"
    entity_id = user.user_id if user is not None else challenge.challenge_id
    request.app.state.audit_log.append(
        actor_zone="api",
        actor_id=actor,
        event_type="auth.otp.verified",
        entity_type="auth",
        entity_id=entity_id,
        payload={"purpose": challenge.purpose},
    )
    if challenge.purpose == "signup" and user is not None:
        session = await auth_service.acreate_session(user)
        _set_session_cookie(response, request, session.session_id)
        session_info = SessionInfoResponse(
            user_id=user.user_id,
            username=user.username,
            role=user.role,
            session_expires_at_utc=session.expires_at_utc,
            reauth_valid_until_utc=session.reauth_valid_until_utc,
            csrf_token=session.csrf_token,
        )
        return VerifyOtpResponse(
            verified=True,
            purpose="signup",
            message="Email verified. Demo viewer session activated.",
            session=session_info,
        )
    return VerifyOtpResponse(
        verified=True,
        purpose="password_reset",
        message="Verification code accepted. You may now set a new password.",
        reset_token=reset_token,
    )


@router.post("/otp/resend", response_model=ResendOtpResponse)
async def resend_otp(body: ResendOtpRequest, request: Request) -> ResendOtpResponse:
    auth_service: AuthService = request.app.state.auth_service
    challenge, code, recipient_email = await auth_service.aresend_otp(body.challenge_id)
    delivery_channel, preview = await _dispatch_otp(
        request, code=code, recipient_email=recipient_email, purpose=challenge.purpose
    )
    request.app.state.audit_log.append(
        actor_zone="api",
        actor_id="anonymous",
        event_type="auth.otp.resent",
        entity_type="auth",
        entity_id=challenge.challenge_id,
        payload={
            "purpose": challenge.purpose,
            "masked_email": challenge.masked_email,
            "delivery_channel": delivery_channel,
        },
    )
    return ResendOtpResponse(
        challenge_id=challenge.challenge_id,
        masked_email=challenge.masked_email,
        expires_in_seconds=OTP_TTL_SECONDS,
        resend_cooldown_seconds=OTP_RESEND_COOLDOWN_SECONDS,
        delivery_channel=delivery_channel,
        dev_otp_preview=preview,
    )


@router.post("/reset-password", response_model=ResetPasswordResponse)
async def reset_password(body: ResetPasswordRequest, request: Request) -> ResetPasswordResponse:
    auth_service: AuthService = request.app.state.auth_service
    user = await auth_service.acomplete_password_reset(body.reset_token, body.new_password)
    request.app.state.audit_log.append(
        actor_zone="api",
        actor_id=user.username,
        event_type="auth.password_reset.completed",
        entity_type="auth",
        entity_id=user.user_id,
        payload={"sessions_revoked": True},
    )
    return ResetPasswordResponse(
        message="Password updated and previous sessions revoked. Please sign in again.",
    )
