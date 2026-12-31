# Landing Page & Operator Auth / OTP Flows

## Overview
This document summarizes the public landing experience and end-to-end authentication flows implemented for the AI Forex Demo Trading Platform.

## Routes
| Route | Component | Purpose |
| --- | --- | --- |
| `/` | `LandingPage` | Public institutional overview showcasing 4-zone isolation, 6-point DemoGuard, 4-state Kill Switch, and dashboard modules. Zero fabricated P&L or profit metrics. |
| `/login` | `LoginPage` | Operator & Viewer sign-in with HttpOnly session cookie + in-memory CSRF token. Supports optional non-sensitive username recall. |
| `/signup` | `SignupPage` | Self-registration strictly scoped to read-only `viewer` accounts after OTP verification and demo-terms acknowledgment. |
| `/forgot-password` | `ForgotPasswordPage` | Step 1 requests an anti-enumeration recovery OTP. Step 2 (after OTP verification) accepts a new strong password and revokes all active sessions. |
| `/verify-otp`, `/otp` | `OtpVerifyPage` | 6-digit OTP verification with paste support, expiry countdown, resend cooldown, lockout alerts, and `local_dev`-only preview helper. |

## Backend API Endpoints (`/api/v1/auth`)
- `POST /api/v1/auth/signup` (`201 Created`) — Creates unverified `Role.VIEWER` user and issues salted SHA-256 OTP challenge.
- `POST /api/v1/auth/forgot-password` (`200 OK`) — Anti-enumeration challenge initiation (returns decoy challenge when account is absent).
- `POST /api/v1/auth/otp/verify` (`200 OK`) — Verifies 6-digit code with constant-time comparison, 10-minute expiry (`410`), and 5-attempt lockout (`429`).
- `POST /api/v1/auth/otp/resend` (`200 OK`) — Rotates OTP code after 30-second cooldown (`429` if called too early).
- `POST /api/v1/auth/reset-password` (`200 OK`) — Atomically consumes single-use 15-minute reset token, hashes new password with `scrypt`, and revokes all prior sessions.

## Safety & Security Invariants
1. **Persistent Demo Banner**: `DEMO MODE ONLY — NO REAL MONEY` renders on `/`, `/login`, `/signup`, `/forgot-password`, and `/verify-otp`.
2. **Least Privilege**: Self-signup always assigns `Role.VIEWER`; operator escalation is impossible through the public API.
3. **No Secret Persistence**: Passwords, OTP codes, CSRF tokens, and reset tokens are never stored in `localStorage` or `sessionStorage`.
4. **No Secret Logging**: Audit events record action metadata (`purpose`, `masked_email`, `sessions_revoked`) only — never raw secrets.
5. **Local Dev OTP Preview**: `dev_otp_preview` is returned solely when `app_env == "local_dev"` and SMTP is disabled; it is always `null` when Gmail SMTP sends the OTP (`delivery_channel: "email"`) or in `staging`.

## PostgreSQL Persistence & Alembic Setup
Set `API_DATABASE_URL` in your local `.env` (gitignored):
```env
API_DATABASE_URL=postgresql+asyncpg://<user>:<password>@127.0.0.1:5432/<database>
```
Apply migrations (creates `auth_users`, `auth_sessions`, `auth_otp_challenges`, and `auth_reset_tokens`):
```powershell
.\.venv\Scripts\alembic.exe upgrade head
```
When `API_DATABASE_URL` is unset, FastAPI automatically uses the in-memory store for hermetic development and testing.

## Gmail SMTP OTP Delivery Setup
1. Enable 2-Step Verification on your Google account.
2. Create a 16-character **App Password** under Google Account → Security → App Passwords.
3. Add these variables to your local `.env` (never commit `.env`):
```env
API_SMTP_ENABLED=true
API_SMTP_HOST=smtp.gmail.com
API_SMTP_PORT=587
API_SMTP_USE_TLS=true
API_SMTP_USERNAME=yourname@gmail.com
API_SMTP_PASSWORD=xxxx xxxx xxxx xxxx
API_SMTP_FROM_EMAIL=yourname@gmail.com
API_SMTP_FROM_NAME=AI Forex Demo Terminal
```
4. Launch both services with `.\scripts\start_local_dashboard.ps1` (loads `.env` safely without echoing secret values).
