import { z } from 'zod';

/** Decimal value serialized as a string, e.g. "1.08452". NEVER parse to float for arithmetic. */
export type DecimalString = string;
export type UtcIso = string;
/** Canonical symbol, ^[A-Z]{6}$ (e.g. "EURUSD"). */
export type CanonicalSymbol = string;
export type Uuid = string;

export const ExecutionModeSchema = z.enum(['paper_sim', 'demo_mt5']);
export type ExecutionMode = z.infer<typeof ExecutionModeSchema>;

export const KillSwitchStateSchema = z.enum([
  'ARMED',
  'HALT_NEW_ENTRIES',
  'EMERGENCY_FLATTEN',
  'LOCKED_OUT',
]);
export type KillSwitchState = z.infer<typeof KillSwitchStateSchema>;

export const OrderStatusSchema = z.enum([
  'RISK_APPROVED',
  'SUBMITTING',
  'ACCEPTED_PENDING',
  'PARTIALLY_FILLED',
  'FILLED',
  'GATEWAY_REJECTED',
  'BROKER_REJECTED',
  'CANCELLED',
  'EXPIRED',
  'UNKNOWN_RECONCILING',
]);
export type OrderStatus = z.infer<typeof OrderStatusSchema>;

export type Role = 'viewer' | 'operator';
export type HealthLevel = 'HEALTHY' | 'DEGRADED' | 'DOWN' | 'UNKNOWN';
export type Timeframe = 'M1' | 'M5' | 'M15' | 'H1' | 'H4' | 'D1';
export type Side = 'BUY' | 'SELL';

export interface SessionInfo {
  user_id: string;
  username: string;
  role: Role;
  session_expires_at_utc: UtcIso;
  reauth_valid_until_utc: UtcIso | null;
  csrf_token?: string | null;
}

export interface Instrument {
  symbol: CanonicalSymbol;
  display_symbol: string;
  base_ccy: string;
  quote_ccy: string;
  pip_size: DecimalString;
  price_digits: number;
  min_lot: DecimalString;
  max_lot: DecimalString;
  lot_step: DecimalString;
  max_spread_pips: DecimalString;
  is_active: boolean;
}

export interface PriceTick {
  symbol: CanonicalSymbol;
  bid: DecimalString;
  ask: DecimalString;
  spread_pips: DecimalString;
  ts_utc: UtcIso;
  is_stale: boolean;
  stale_threshold_ms: number;
}

export interface KillSwitchStatus {
  state: KillSwitchState;
  updated_at_utc: UtcIso;
  updated_by: string;
  trigger_source: string | null;
  trigger_reason: string | null;
  sentinel_present: boolean;
  flatten_progress: { open_remaining: number; attempts: number } | null;
}

export interface RearmPreflightCheck {
  id:
    | 'MT5_DEMO_VERIFIED'
    | 'FEEDS_FRESH'
    | 'DB_AUDIT_HEALTHY'
    | 'RISK_WITHIN_LIMITS'
    | 'ZERO_UNRECONCILED'
    | 'OS_SENTINEL_CLEARED'
    | 'NTP_SKEW_OK';
  passed: boolean;
  detail: string;
  not_applicable?: boolean;
}

export interface RearmPreflight {
  evaluated_at_utc: UtcIso;
  all_passed: boolean;
  checks: RearmPreflightCheck[];
}

export interface ComponentHealth {
  id: string;
  label: string;
  level: HealthLevel;
  last_heartbeat_utc: UtcIso | null;
  detail: string | null;
}

export interface SystemHealth {
  execution_mode: ExecutionMode;
  demo_verified: boolean;
  live_trading_enabled: false;
  runtime_llm_enabled: boolean;
  leds: { mt5: HealthLevel; feed: HealthLevel; db: HealthLevel; risk: HealthLevel };
  components: ComponentHealth[];
  ntp_skew_ms: number | null;
  demo_verification: { check: string; passed: boolean }[] | null;
  account_login_masked: string | null;
  margin_mode: string | null;
  reconciliation: { last_run_utc: UtcIso | null; status: 'OK' | 'MISMATCH' | 'RUNNING' | 'NEVER' };
}

export interface PortfolioSnapshot {
  execution_mode: ExecutionMode;
  account_ccy: string;
  balance: DecimalString;
  equity: DecimalString;
  margin_used: DecimalString;
  free_margin: DecimalString;
  margin_level_pct: DecimalString | null;
  floating_pnl: DecimalString;
  daily_pnl: DecimalString;
  daily_start_equity: DecimalString;
  peak_equity: DecimalString;
  daily_dd_pct: DecimalString;
  weekly_dd_pct: DecimalString;
  max_dd_pct: DecimalString;
  open_positions_count: number;
  captured_at_utc: UtcIso;
}

export interface RuleCheck {
  gate: number;
  rule: string;
  passed: boolean | null;
  observed: string | null;
  limit: string | null;
  code: string | null;
  math: string | null;
}

export interface RiskDecisionSummary {
  decision_id: Uuid;
  proposal_id: Uuid;
  correlation_id: Uuid;
  symbol: CanonicalSymbol;
  side: Side;
  verdict: 'APPROVED' | 'REJECTED';
  primary_code: string | null;
  rejection_codes: string[];
  approved_lot_size: DecimalString | null;
  approved_sl: DecimalString | null;
  approved_tp: DecimalString | null;
  policy_version_id: string;
  decided_at_utc: UtcIso;
}

export interface RiskPolicyView {
  policy_version_id: string;
  approved_by_human: string;
  effective_from_utc: UtcIso;
  limits: { key: string; value: DecimalString | number | string; unit: string; label: string }[];
  daily_dd_limit_pct: DecimalString;
  weekly_dd_limit_pct: DecimalString;
  max_dd_limit_pct: DecimalString;
  max_open_positions: number;
}

export interface Position {
  position_id: Uuid;
  correlation_id: Uuid;
  execution_mode: ExecutionMode;
  symbol: CanonicalSymbol;
  side: Side;
  open_lot: DecimalString;
  remaining_lot: DecimalString;
  entry_price: DecimalString;
  current_sl: DecimalString;
  current_tp: DecimalString;
  unrealized_pnl: DecimalString;
  status: 'OPEN' | 'CLOSED' | 'RECONCILING';
  opened_at_utc: UtcIso;
}

export interface Order {
  order_id: Uuid;
  client_order_id: string;
  correlation_id: Uuid;
  execution_mode: ExecutionMode;
  symbol: CanonicalSymbol;
  side: Side;
  volume_lots: DecimalString;
  status: OrderStatus;
  broker_retcode: number | null;
  updated_at_utc: UtcIso;
  status_history: { status: OrderStatus; at_utc: UtcIso }[];
}

export interface ClosedTrade {
  position_id: Uuid;
  correlation_id: Uuid;
  symbol: CanonicalSymbol;
  side: Side;
  lots: DecimalString;
  entry_price: DecimalString;
  exit_price: DecimalString;
  gross_pnl: DecimalString;
  commission: DecimalString;
  swap: DecimalString;
  net_pnl: DecimalString;
  slippage_pips: DecimalString | null;
  close_reason: string;
  opened_at_utc: UtcIso;
  closed_at_utc: UtcIso;
}

export interface HitlApproval {
  proposal_id: Uuid;
  correlation_id: Uuid;
  symbol: CanonicalSymbol;
  side: Side;
  entry_price_ref: DecimalString;
  proposed_sl: DecimalString;
  proposed_tp: DecimalString;
  evaluation_verdict: 'PASS';
  indicative_risk: RuleCheck[] | null;
  created_at_utc: UtcIso;
  expires_at_utc: UtcIso;
}

export const HitlDecisionResponseSchema = z
  .object({
    proposal_id: z.string(),
    outcome: z.enum([
      'RISK_APPROVED_ORDER_CREATED',
      'RISK_REJECTED',
      'PROPOSAL_EXPIRED',
      'REJECTED_BY_OPERATOR',
      'KILL_SWITCH_ACTIVE',
    ]),
    order_id: z.string().nullable(),
    rejection_codes: z.array(z.string()),
  })
  .strict();

export type HitlDecisionResponse = z.infer<typeof HitlDecisionResponseSchema>;

export interface AlertItem {
  id: Uuid;
  severity: 'INFO' | 'WARNING' | 'CRITICAL';
  code: string;
  message: string;
  correlation_id: Uuid | null;
  created_at_utc: UtcIso;
  acked_at_utc: UtcIso | null;
  acked_by: string | null;
}

export interface AuditEvent {
  seq_id: number;
  event_id: Uuid;
  occurred_at_utc: UtcIso;
  actor_zone: string;
  actor_id: string;
  event_type: string;
  entity_type: string;
  entity_id: string;
  correlation_id: Uuid | null;
  payload: unknown;
  record_hash: string;
}

export interface Candle {
  symbol: CanonicalSymbol;
  timeframe: Timeframe;
  open_time_utc: UtcIso;
  open: DecimalString;
  high: DecimalString;
  low: DecimalString;
  close: DecimalString;
  tick_volume: number;
  spread_open_pts: number | null;
  spread_max_pts: number | null;
  spread_close_pts: number | null;
  spread_quality: string;
  is_complete: boolean;
  is_session_gap: boolean;
}

export interface SupportResistanceZoneView {
  zone_low: DecimalString;
  zone_high: DecimalString;
  zone_type: 'support' | 'resistance';
  touches: number;
  strength: number;
  timeframe: Timeframe;
}

export interface TechnicalChecklistItemView {
  key: string;
  passed: boolean | null;
  label: string;
}

export interface TechnicalAnalysisView {
  symbol: CanonicalSymbol;
  timeframe: Timeframe;
  status: 'ok' | 'insufficient_data';
  bars_available: number;
  bars_required: number;
  analyzer_version: string;
  candle_open_time_utc: UtcIso | null;
  trend: string | null;
  trend_strength: string | null;
  volatility_class: string | null;
  market_condition: string | null;
  checklist?: TechnicalChecklistItemView[];
  sr_zones?: SupportResistanceZoneView[];
}

export interface CalendarEvent {
  event_id: string;
  provider: string;
  currency: string;
  category: string;
  impact: string;
  title: string;
  scheduled_time_utc: UtcIso;
  blackout_start_utc: UtcIso | null;
  blackout_end_utc: UtcIso | null;
  actual: string | null;
  forecast: string | null;
  previous: string | null;
}

export interface SessionState {
  as_of_utc: UtcIso;
  active_sessions: ('SYDNEY' | 'TOKYO' | 'LONDON' | 'NEW_YORK')[];
  stale_regime: 'ACTIVE_5S' | 'OFFPEAK_15S';
  active_blackout: { kind: string; label: string; ends_at_utc: UtcIso } | null;
  next_blackout?: { kind: string; label: string; starts_at_utc: UtcIso } | null;
}

export const UUID_REGEX = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
