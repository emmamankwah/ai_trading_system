export interface SafetyPillar {
  title: string;
  description: string;
  badge: string;
}

export interface ArchitectureZone {
  zone: string;
  title: string;
  boundary: string;
  responsibilities: string[];
}

export interface KillSwitchStateSpec {
  state: 'ARMED' | 'HALT_NEW_ENTRIES' | 'EMERGENCY_FLATTEN' | 'LOCKED_OUT';
  label: string;
  tone: 'positive' | 'warning' | 'negative' | 'muted';
  summary: string;
  requiresStepUp: boolean;
}

export interface DemoGuardCheckSpec {
  id: string;
  label: string;
  requirement: string;
}

export interface WorkspaceModuleSpec {
  route: string;
  title: string;
  description: string;
  statusNote: string;
}

export interface WorkflowStepSpec {
  step: string;
  title: string;
  detail: string;
}

export interface FaqItemSpec {
  question: string;
  answer: string;
}

export const SAFETY_PILLARS: SafetyPillar[] = [
  {
    title: 'Demo-Only Execution Ceiling',
    badge: 'HARD-LOCKED',
    description:
      'live_trading_enabled is permanently locked to false at the schema and API layers. Only paper_sim and verified demo_mt5 modes are representable.',
  },
  {
    title: 'Deterministic Risk Gate',
    badge: 'ZERO AI OVERRIDE',
    description:
      'AI agents generate advisory proposals only. Every order requires validation against hard position, spread, news blackout, and drawdown limits.',
  },
  {
    title: '4-State Fail-Closed Kill Switch',
    badge: 'CTRL+SHIFT+K',
    description:
      'Instant REST-backed halt with OS sentinel lockfile, step-up password re-authentication, and mandatory pre-flight clearance before re-arming.',
  },
  {
    title: 'Hash-Chained Audit Ledger',
    badge: 'SHA-256',
    description:
      'Safety transitions, authentication events, and operational decisions are appended to a tamper-evident SHA-256 linked audit chain.',
  },
];

export const ARCHITECTURE_ZONES: ArchitectureZone[] = [
  {
    zone: 'ZONE 1',
    title: 'Market Data & Research Plane',
    boundary: 'Read-only feeds',
    responsibilities: [
      'Normalizes MT5 demo ticks and OHLCV candles with strict staleness checks',
      'Tracks Sydney, Tokyo, London, and New York FX session regimes',
      'Enforces economic calendar news-blackout windows',
    ],
  },
  {
    zone: 'ZONE 2',
    title: 'Strategy & Advisory Agents',
    boundary: 'No broker creds',
    responsibilities: [
      'Produces technical snapshots, S/R zones, and volatility regime flags',
      'Outputs advisory proposals without lot size or execution authority',
      'Zero direct access to MT5 credentials or order endpoints',
    ],
  },
  {
    zone: 'ZONE 3',
    title: 'Deterministic Risk Engine',
    boundary: 'Authoritative gate',
    responsibilities: [
      'Enforces max drawdown, spread ceiling, and open position limits',
      'Signs short-lived approval tokens bound to exact risk parameters',
      'Blocks execution whenever Kill Switch is not ARMED',
    ],
  },
  {
    zone: 'ZONE 4',
    title: 'Isolated MT5 Demo Gateway',
    boundary: '6-point DemoGuard',
    responsibilities: [
      'Executes 6-point verification confirming server and margin demo mode',
      'Reconciles broker tickets and prevents replay via idempotency ledger',
      'Exposed only through authenticated control-plane boundaries',
    ],
  },
];

export const KILL_SWITCH_STATES: KillSwitchStateSpec[] = [
  {
    state: 'ARMED',
    label: 'Trading Armed [DEMO]',
    tone: 'positive',
    summary: 'Demo execution permitted when all deterministic risk gates and health checks pass.',
    requiresStepUp: false,
  },
  {
    state: 'HALT_NEW_ENTRIES',
    label: 'Halt New Entries',
    tone: 'warning',
    summary: 'Blocks new demo positions immediately while allowing controlled monitoring of open exposure.',
    requiresStepUp: false,
  },
  {
    state: 'EMERGENCY_FLATTEN',
    label: 'Emergency Flatten',
    tone: 'negative',
    summary: 'Stops all entries and tracks risk-reducing closure attempts until demo exposure is clear.',
    requiresStepUp: true,
  },
  {
    state: 'LOCKED_OUT',
    label: 'Locked Out (Default Boot)',
    tone: 'muted',
    summary: 'Fail-closed startup posture requiring pre-flight checks, phrase confirmation, and step-up reauth.',
    requiresStepUp: true,
  },
];

export const DEMOGUARD_CHECKS: DemoGuardCheckSpec[] = [
  { id: 'DG-1', label: 'Demo Server Allowlist', requirement: 'Broker server name matches approved demo servers only' },
  { id: 'DG-2', label: 'Account Login Allowlist', requirement: 'Account login matches explicit local demo allowlist' },
  { id: 'DG-3', label: 'Trade Mode Check', requirement: 'MT5 reports ACCOUNT_TRADE_MODE_DEMO (never real/contest)' },
  { id: 'DG-4', label: 'Margin Mode Verified', requirement: 'Margin accounting mode explicitly validated on connect' },
  { id: 'DG-5', label: 'No Live Flag Leak', requirement: 'Control plane hard-locks live_trading_enabled to false' },
  { id: 'DG-6', label: 'Sentinel Lockfile Clear', requirement: 'OS-level KILL_SWITCH.LOCK must be absent before arming' },
];

export const WORKSPACE_MODULES: WorkspaceModuleSpec[] = [
  {
    route: '/overview',
    title: 'Command Center',
    description: 'Live safety state, drawdown circuit breakers, reconciliation status, and account snapshot panels.',
    statusNote: 'API-backed · No fabrication',
  },
  {
    route: '/markets',
    title: 'FX Trader Workspace',
    description: 'Full-bleed candlestick charts, multi-timeframe split mode, S/R overlays, and technical checklists.',
    statusNote: 'MT5 Demo & Paper Feed',
  },
  {
    route: '/risk',
    title: 'Read-Only Risk Console',
    description: 'Immutable policy thresholds, gate-by-gate rejection codes, and strict zero-edit safety controls.',
    statusNote: 'Zero editable inputs',
  },
  {
    route: '/positions',
    title: 'Positions & 10-State Orders',
    description: 'Tracks canonical order lifecycle from RISK_APPROVED through FILLED or UNKNOWN_RECONCILING.',
    statusNote: 'Idempotent ledger',
  },
  {
    route: '/intelligence',
    title: 'Multi-Agent Monitor',
    description: 'Inspects advisory agent outputs, proposal evaluations, and LLM runtime guard status.',
    statusNote: 'Advisory-only zone',
  },
  {
    route: '/system',
    title: 'System Health & Audit',
    description: 'Real-time MT5, Feed, DB, and Risk LEDs alongside the SHA-256 hash-chained audit trail.',
    statusNote: 'Tamper-evident log',
  },
];

export const WORKFLOW_TIMELINE: WorkflowStepSpec[] = [
  {
    step: '01',
    title: 'Verify & Authenticate',
    detail: 'Create a read-only Demo Viewer account, verify via 6-digit OTP, and establish an HttpOnly + CSRF session.',
  },
  {
    step: '02',
    title: 'Inspect Live Market Feeds',
    detail: 'Monitor FX pair spreads, candle feeds, session overlaps, and economic calendar blackout windows.',
  },
  {
    step: '03',
    title: 'Enforce Deterministic Risk',
    detail: 'Review how every proposal is checked against drawdown limits, stale-tick rules, and policy ceilings.',
  },
  {
    step: '04',
    title: 'Audit Every Transition',
    detail: 'Trace end-to-end correlation IDs and confirm Kill Switch state changes inside the hash-chained audit log.',
  },
];

export const SECURITY_FAQS: FaqItemSpec[] = [
  {
    question: 'Can this platform trade real money or connect to a live broker account?',
    answer:
      'No. Both the API schema and MT5 gateway hard-lock execution to paper_sim or verified demo_mt5. Live trading is non-representable in the codebase and requires separate explicit human architecture approval.',
  },
  {
    question: 'What role does a newly registered account receive?',
    answer:
      'Every self-registered account is strictly provisioned with the read-only viewer role after OTP verification. Privileged operator controls (such as Kill Switch re-arm) are provisioned out-of-band and require CSRF plus step-up password re-authentication.',
  },
  {
    question: 'Why does OTP verification show a preview banner in local development?',
    answer:
      'When running locally with app_env=local_dev and no SMTP server configured, the API returns dev_otp_preview so you can test the full 6-digit verification flow end to end. In non-local environments, dev_otp_preview is always omitted.',
  },
  {
    question: 'Are broker credentials or passwords ever shared with AI agents?',
    answer:
      'Never. Broker credentials stay strictly isolated inside the local MT5 Demo Gateway environment, outside the frontend bundle, audit log, and agent contexts.',
  },
];
