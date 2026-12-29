# Frontend Specification Independent Review Log

- **Reviewed Artifact**: [frontend_spec.md](file:///C:/Users/emman/Desktop/ai_trading_system/docs/frontend/frontend_spec.md)
- **Review Date**: 2026-12-29
- **Sources Cross-Checked**: `AGENTS.md`, `docs/architecture/mission_001_architecture.md`, `docs/adr/ADR-001-phase0-architecture-defaults.md`

---

## 1. Review Verdicts

| Reviewer | Verdict | Findings |
|---|---|---|
| **Supervisor** | `APPROVED` | 0 P0, 0 P1, 4 P2 (non-blocking) |
| **Security Auditor** | `APPROVED_WITH_CONDITIONS` | 0 P0, 6 P1, 4 P2 |

---

## 2. Findings & Resolutions

### Security Auditor — P1 (Resolved in `frontend_spec.md`)

| ID | Finding | Resolution Applied |
|---|---|---|
| **SEC P1-1** | `Secure` cookie flag on plain-HTTP `127.0.0.1` & cookie path scoping (`__Host-` prefixes) unspecified | Updated §9 `S-1` and §12.1 `D-7`: recommend local TLS (`mkcert`) in Phase 1, require strict `local_dev + 127.0.0.1 + http` gate if plain HTTP is ever used, and specify `__Host-access_token` (`Path=/`) and `__Host-refresh_token` (`Path=/api/v1/auth`). |
| **SEC P1-2** | WS ticket fallback via `Sec-WebSocket-Protocol` risks proxy/HTTP log capture | Updated §5.5, §9 `S-2`, §11 `GAP-34`: locked WS ticket transport exclusively to first-frame auth (`{"type": "auth", "ticket": "..."}`) with a 3–5s server auth timeout. |
| **SEC P1-3** | Step-up re-auth 120s replay window & missing `Idempotency-Key` on re-arm | Updated §6.3: made step-up re-auth single-use (invalidated on successful re-arm or 120s expiry), added `Idempotency-Key` to `POST /safety/kill-switch/rearm`, mandated atomic server-side Gate 1 + step-up check, and required immediate password clearing on submit. |
| **SEC P1-4** | Exposure of 8-char `approval_token_hash` prefix in Inspector drawer | Updated §4.8 and §11 `GAP-14`: explicitly prohibited exposing `approval_token_id`, `approval_token_hash`, or any prefix thereof; tracing uses `decision_id` and `correlation_id`. |
| **SEC P1-5** | CSV formula injection guard omitted `\t`, `\r`, leading-whitespace payloads, and header metadata sanitization | Updated §4.5: stripped `\r`/`\n` from header metadata and updated formula guard to prefix any cell whose `lstrip()` starts with `=`, `+`, `-`, `@`, `\t`, `\r` (with explicit exemption only for validated negative numeric money strings `^-\d+(\.\d+)?$`). |
| **SEC P1-6** | CSP `style-src 'self'` compatibility check & `connect-src` port pinning / `worker-src 'self'` | Updated §9 `S-4` and `S-5`: added `worker-src 'self'`, pinned `connect-src` to exact `127.0.0.1:<port>`, forbade `'unsafe-inline'`, and required Phase 6 verification of chart/UI library compatibility. |

### Security Auditor & Supervisor — P2 (Resolved / Tracked)

| ID | Finding | Resolution Applied |
|---|---|---|
| **SUP P2-1** | `runtime_llm_enabled` missing from `SystemHealth` & `GAP-09` | Added `runtime_llm_enabled: boolean` to `SystemHealth` (§5.2) and `GAP-09` (§11). |
| **SUP P2-2** | `POST /auth/login` and `POST /auth/refresh` response/CSRF rotation missing from `GAP-01` | Expanded `GAP-01` (§11) to include `/auth/login` and `/auth/refresh` contracts and CSRF rotation. |
| **SUP P2-3** | CSP `connect-src` vs local TLS (`D-7`) | Updated §9 `S-4` to include `wss://127.0.0.1:<port>` when local TLS is used. |
| **SUP P2-4** | Clarify `approval_token_hash` vs `NG-4` | Resolved alongside `SEC P1-4` (completely prohibited). |
| **SEC P2-1** | Mandate server-side masking of `account_login` | Updated §9 `S-12` to require FastAPI server-side masking before serialization. |
| **SEC P2-2** | Lock `D-8` (`build.sourcemap: false`) & add ESLint XSS guard | Locked `D-8` and §9 `S-10` to `build.sourcemap: false`; added CI ESLint ban on `dangerouslySetInnerHTML`, `innerHTML`, `outerHTML`, `eval`, `new Function` in §9 `S-9`. |
| **SEC P2-3** | Prefer server-issued in-memory `X-CSRF-Token` | Updated §9 `S-3` to specify server-issued in-memory `X-CSRF-Token` across all mutating endpoints including auth mutations. |
| **SEC P2-4** | Add `/login` to §2 route table & client telemetry to §11 | Added `/login` to §2 and `GAP-36` (`POST /api/v1/telemetry/client`) to §11. |

---

## 3. Open Items for Chief Architect / Human Sign-Off (Before Phase 6)
1. Resolve the 36 API contract gaps in `frontend_spec.md` §11 (especially `GAP-02/05/06/07/08` for WS and kill-switch contracts, and `GAP-30/31/34/35`).
2. Confirm `D-7` (local TLS via `mkcert` in Phase 1 vs strict `local_dev` HTTP exception) and `D-1`–`D-6` in `frontend_spec.md` §12.1.
