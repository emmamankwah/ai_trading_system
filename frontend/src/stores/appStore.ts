import { create } from 'zustand';
import {
  applyThemeToDocument,
  loadStoredTheme,
  saveStoredTheme,
  type ThemeId,
} from '@/lib/themes';
import type { CanonicalSymbol, DecimalString, PriceTick } from '@/types/domain';

export type WsChannelStatus = 'connecting' | 'open' | 'reconnecting' | 'closed';

export interface ChannelState {
  status: WsChannelStatus;
  lastSeq: number | null;
  lastMessageAtMs: number | null;
  disconnectedSinceMs: number | null;
}

export interface ToastMessage {
  id: string;
  tone: 'info' | 'warning' | 'error' | 'success';
  title: string;
  detail?: string;
}

interface AppStoreState {
  // connectionSlice
  channels: {
    market: ChannelState;
    dashboard: ChannelState;
  };
  degraded: boolean;
  setChannelState: (channel: 'market' | 'dashboard', patch: Partial<ChannelState>) => void;
  setDegraded: (degraded: boolean) => void;

  // tickSlice (written by rAF flusher)
  ticks: Record<CanonicalSymbol, PriceTick & { prevBid?: DecimalString }>;
  commitTicks: (batch: Map<CanonicalSymbol, PriceTick>) => void;

  // clockSlice
  serverOffsetMs: number;
  offsetWarning: boolean;
  setServerOffsetMs: (offsetMs: number) => void;

  // uiSlice (non-sensitive only, persisted to sessionStorage)
  theme: ThemeId;
  setTheme: (theme: ThemeId) => void;
  navCollapsed: boolean;
  compactDensity: boolean;
  shortcutsEnabled: boolean;
  toggleNavCollapsed: () => void;
  toggleDensity: () => void;
  toggleShortcuts: () => void;

  // toastSlice & a11y announcements
  latestTradeReportId: string | null;
  unackedAlertsCount: number;
  setLatestTradeReportId: (id: string | null) => void;
  setUnackedAlertsCount: (count: number) => void;
  toasts: ToastMessage[];
  pushToast: (toast: Omit<ToastMessage, 'id'>) => void;
  dismissToast: (id: string) => void;
  assertiveAnnouncement: string;
  politeAnnouncement: string;
  announceAssertive: (msg: string) => void;
  announcePolite: (msg: string) => void;
}

const UI_STORAGE_KEY = 'aifx_ui_prefs_v1';

function loadUiPrefs(): { navCollapsed: boolean; compactDensity: boolean; shortcutsEnabled: boolean } {
  try {
    const raw = window.sessionStorage.getItem(UI_STORAGE_KEY);
    if (!raw) return { navCollapsed: false, compactDensity: false, shortcutsEnabled: true };
    const parsed = JSON.parse(raw) as Partial<{
      navCollapsed: boolean;
      compactDensity: boolean;
      shortcutsEnabled: boolean;
    }>;
    return {
      navCollapsed: Boolean(parsed.navCollapsed),
      compactDensity: Boolean(parsed.compactDensity),
      shortcutsEnabled: parsed.shortcutsEnabled ?? true,
    };
  } catch {
    return { navCollapsed: false, compactDensity: false, shortcutsEnabled: true };
  }
}

function saveUiPrefs(prefs: { navCollapsed: boolean; compactDensity: boolean; shortcutsEnabled: boolean }): void {
  try {
    window.sessionStorage.setItem(UI_STORAGE_KEY, JSON.stringify(prefs));
  } catch {
    // Ignore storage quota errors
  }
}

const initialPrefs = typeof window !== 'undefined'
  ? loadUiPrefs()
  : { navCollapsed: false, compactDensity: false, shortcutsEnabled: true };

const initialTheme = loadStoredTheme();
if (typeof document !== 'undefined') {
  applyThemeToDocument(initialTheme);
}

export const useAppStore = create<AppStoreState>((set) => ({
  channels: {
    market: { status: 'closed', lastSeq: null, lastMessageAtMs: null, disconnectedSinceMs: null },
    dashboard: { status: 'closed', lastSeq: null, lastMessageAtMs: null, disconnectedSinceMs: null },
  },
  degraded: false,
  setChannelState: (channel, patch) =>
    set((state) => ({
      channels: {
        ...state.channels,
        [channel]: { ...state.channels[channel], ...patch },
      },
    })),
  setDegraded: (degraded) => set({ degraded }),

  ticks: {},
  commitTicks: (batch) =>
    set((state) => {
      if (batch.size === 0) return state;
      const next = { ...state.ticks };
      for (const [symbol, tick] of batch.entries()) {
        const existing = next[symbol];
        if (existing && tick.ts_utc < existing.ts_utc) continue;
        next[symbol] = {
          ...tick,
          prevBid: existing?.bid,
        };
      }
      return { ticks: next };
    }),

  serverOffsetMs: 0,
  offsetWarning: false,
  setServerOffsetMs: (offsetMs) =>
    set({
      serverOffsetMs: offsetMs,
      offsetWarning: Math.abs(offsetMs) > 2000,
    }),

  theme: initialTheme,
  setTheme: (theme) => {
    saveStoredTheme(theme);
    applyThemeToDocument(theme);
    set({ theme });
  },
  navCollapsed: initialPrefs.navCollapsed,
  compactDensity: initialPrefs.compactDensity,
  shortcutsEnabled: initialPrefs.shortcutsEnabled,
  toggleNavCollapsed: () =>
    set((state) => {
      const next = !state.navCollapsed;
      saveUiPrefs({
        navCollapsed: next,
        compactDensity: state.compactDensity,
        shortcutsEnabled: state.shortcutsEnabled,
      });
      return { navCollapsed: next };
    }),
  toggleDensity: () =>
    set((state) => {
      const next = !state.compactDensity;
      saveUiPrefs({
        navCollapsed: state.navCollapsed,
        compactDensity: next,
        shortcutsEnabled: state.shortcutsEnabled,
      });
      return { compactDensity: next };
    }),
  toggleShortcuts: () =>
    set((state) => {
      const next = !state.shortcutsEnabled;
      saveUiPrefs({
        navCollapsed: state.navCollapsed,
        compactDensity: state.compactDensity,
        shortcutsEnabled: next,
      });
      return { shortcutsEnabled: next };
    }),

  latestTradeReportId: null,
  unackedAlertsCount: 0,
  setLatestTradeReportId: (id) => set({ latestTradeReportId: id }),
  setUnackedAlertsCount: (count) => set({ unackedAlertsCount: count }),
  toasts: [],
  pushToast: (toast) =>
    set((state) => ({
      toasts: [...state.toasts.slice(-4), { ...toast, id: crypto.randomUUID() }],
    })),
  dismissToast: (id) =>
    set((state) => ({
      toasts: state.toasts.filter((t) => t.id !== id),
    })),
  assertiveAnnouncement: '',
  politeAnnouncement: '',
  announceAssertive: (msg) => set({ assertiveAnnouncement: msg }),
  announcePolite: (msg) => set({ politeAnnouncement: msg }),
}));
