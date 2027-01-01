import { apiFetch } from '@/lib/api';
import { useAppStore } from '@/stores/appStore';
import type { CanonicalSymbol, PriceTick } from '@/types/domain';

interface WsTicketResponse {
  ticket: string;
  expires_at_utc: string;
}

export type DashboardEventCallback = (eventType: string, payload: unknown) => void;

/**
 * WebSocket manager implementing first-frame ticket auth (never URL/Sec-WebSocket-Protocol),
 * exponential backoff (0.5s - 15s), >15s degraded mode, and rAF coalescing for market ticks.
 */
export class DashboardWsClient {
  private readonly channel: 'market' | 'dashboard';
  private readonly onDashboardEvent?: DashboardEventCallback;
  private ws: WebSocket | null = null;
  private stopped = false;
  private attempt = 0;
  private reconnectTimer: number | null = null;
  private tickBuffer = new Map<CanonicalSymbol, PriceTick>();
  private rafScheduled = false;

  constructor(channel: 'market' | 'dashboard', onDashboardEvent?: DashboardEventCallback) {
    this.channel = channel;
    this.onDashboardEvent = onDashboardEvent;
  }

  public start(): void {
    this.stopped = false;
    void this.connect();
  }

  public stop(): void {
    this.stopped = true;
    if (this.reconnectTimer !== null) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    useAppStore.getState().setChannelState(this.channel, { status: 'closed' });
  }

  private async connect(): Promise<void> {
    if (this.stopped) return;
    const store = useAppStore.getState();
    store.setChannelState(this.channel, { status: 'connecting' });

    let ticketRes: WsTicketResponse;
    try {
      ticketRes = await apiFetch<WsTicketResponse>('/api/v1/auth/ws-ticket', {
        method: 'POST',
        body: { channel: this.channel },
        producerPhase: 'Phase 6',
      });
    } catch {
      this.scheduleReconnect();
      return;
    }

    if (this.stopped) return;
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${proto}//${window.location.host}/ws/v1/${this.channel}`;
    const socket = new WebSocket(wsUrl);
    this.ws = socket;

    socket.onopen = () => {
      this.attempt = 0;
      // Ticket sent exclusively in first WS frame (Security P1-2)
      socket.send(JSON.stringify({ type: 'auth', ticket: ticketRes.ticket }));
      useAppStore.getState().setChannelState(this.channel, {
        status: 'open',
        disconnectedSinceMs: null,
        lastMessageAtMs: Date.now(),
      });
      if (this.channel === 'dashboard') {
        useAppStore.getState().setDegraded(false);
      }
    };

    socket.onmessage = (event) => {
      useAppStore.getState().setChannelState(this.channel, { lastMessageAtMs: Date.now() });
      try {
        const msg = JSON.parse(String(event.data)) as {
          type?: string;
          payload?: unknown;
        };
        if (this.channel === 'market' && msg.type === 'market.tick.valid' && msg.payload) {
          const tick = msg.payload as PriceTick;
          this.tickBuffer.set(tick.symbol, tick);
          this.scheduleTickFlush();
        } else if (
          this.channel === 'dashboard' &&
          typeof msg.type === 'string' &&
          msg.type !== 'heartbeat' &&
          msg.type !== 'hello'
        ) {
          this.onDashboardEvent?.(msg.type, msg.payload);
        }
      } catch {
        // Ignore malformed frame
      }
    };

    socket.onclose = () => {
      this.ws = null;
      if (!this.stopped) {
        this.scheduleReconnect();
      }
    };

    socket.onerror = () => {
      socket.close();
    };
  }

  private scheduleReconnect(): void {
    if (this.stopped) return;
    const store = useAppStore.getState();
    const now = Date.now();
    const current = store.channels[this.channel];
    const disconnectedSince = current.disconnectedSinceMs ?? now;
    store.setChannelState(this.channel, {
      status: 'reconnecting',
      disconnectedSinceMs: disconnectedSince,
    });
    if (this.channel === 'dashboard' && now - disconnectedSince > 15000) {
      store.setDegraded(true);
    }
    const baseMs = Math.min(15000, 500 * 2 ** this.attempt);
    const jitter = baseMs * (0.8 + Math.random() * 0.4);
    this.attempt += 1;
    this.reconnectTimer = window.setTimeout(() => void this.connect(), jitter);
  }

  private scheduleTickFlush(): void {
    if (this.rafScheduled) return;
    this.rafScheduled = true;
    const flush = () => {
      this.rafScheduled = false;
      if (this.tickBuffer.size === 0) return;
      const batch = new Map(this.tickBuffer);
      this.tickBuffer.clear();
      useAppStore.getState().commitTicks(batch);
    };
    if (document.hidden) {
      window.setTimeout(flush, 1000);
    } else {
      window.requestAnimationFrame(flush);
    }
  }
}

/**
 * Maps dashboard WebSocket event types to TanStack Query cache keys to invalidate.
 */
export function getQueryKeysForDashboardEvent(eventType: string): string[][] {
  switch (eventType) {
    case 'strategy.signal.updated':
      return [['intelligence', 'signals'], ['intelligence', 'status']];
    case 'safety.approval.pending':
    case 'safety.approval.resolved':
      return [['safety', 'approvals'], ['intelligence', 'status']];
    case 'risk.verdict.issued':
      return [['risk', 'verdicts']];
    case 'execution.order.updated':
      return [['trades'], ['portfolio'], ['audit', 'events']];
    case 'portfolio.snapshot.updated':
      return [['portfolio']];
    case 'alert.updated':
      return [['alerts']];
    case 'calendar.blackout.updated':
      return [['calendar', 'events'], ['market', 'session']];
    default:
      return [];
  }
}
