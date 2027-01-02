export type ThemeId = 'obsidian' | 'daylight' | 'terminal' | 'emerald';

export const DEFAULT_THEME_ID: ThemeId = 'obsidian';
export const THEME_STORAGE_KEY = 'aifx_theme_v1';

export interface ThemeChartPalette {
  background: string;
  textColor: string;
  gridColor: string;
  borderColor: string;
  crosshairColor: string;
  crosshairLabelBg: string;
  upColor: string;
  downColor: string;
  volUpColor: string;
  volDownColor: string;
  ema20Color: string;
  ema50Color: string;
  ema200Color: string;
  bbOuterColor: string;
  bbMidColor: string;
  supportColor: string;
  resistanceColor: string;
  rsiColor: string;
  rsiOverboughtColor: string;
  rsiOversoldColor: string;
  macdLineColor: string;
  macdSignalColor: string;
  macdHistUpColor: string;
  macdHistDownColor: string;
  bidLineColor: string;
  askLineColor: string;
}

export interface ThemeDefinition {
  id: ThemeId;
  name: string;
  shortName: string;
  description: string;
  colorScheme: 'dark' | 'light';
  swatches: [string, string, string];
  chart: ThemeChartPalette;
}

export const THEMES: readonly ThemeDefinition[] = [
  {
    id: 'obsidian',
    name: 'Obsidian Desk',
    shortName: 'Obsidian',
    description: 'Default dark · Cobalt',
    colorScheme: 'dark',
    swatches: ['#090D12', '#18202C', '#38BDF8'],
    chart: {
      background: '#090D12',
      textColor: '#A5B4C6',
      gridColor: '#131B26',
      borderColor: '#242F40',
      crosshairColor: '#38485E',
      crosshairLabelBg: '#18202C',
      upColor: '#26A69A',
      downColor: '#EF5350',
      volUpColor: 'rgba(38, 166, 154, 0.28)',
      volDownColor: 'rgba(239, 83, 80, 0.28)',
      ema20Color: '#38BDF8',
      ema50Color: '#F2C94C',
      ema200Color: '#BC8CFF',
      bbOuterColor: 'rgba(133, 150, 170, 0.65)',
      bbMidColor: 'rgba(133, 150, 170, 0.45)',
      supportColor: 'rgba(38, 166, 154, 0.72)',
      resistanceColor: 'rgba(239, 83, 80, 0.72)',
      rsiColor: '#A371F7',
      rsiOverboughtColor: 'rgba(239, 83, 80, 0.5)',
      rsiOversoldColor: 'rgba(38, 166, 154, 0.5)',
      macdLineColor: '#38BDF8',
      macdSignalColor: '#F2C94C',
      macdHistUpColor: 'rgba(38, 166, 154, 0.7)',
      macdHistDownColor: 'rgba(239, 83, 80, 0.7)',
      bidLineColor: 'rgba(38, 166, 154, 0.85)',
      askLineColor: 'rgba(239, 83, 80, 0.75)',
    },
  },
  {
    id: 'daylight',
    name: 'Brokerage Daylight',
    shortName: 'Daylight',
    description: 'Light desk · High contrast',
    colorScheme: 'light',
    swatches: ['#F4F7FA', '#FFFFFF', '#0369A1'],
    chart: {
      background: '#FFFFFF',
      textColor: '#334155',
      gridColor: '#E2E8F0',
      borderColor: '#CBD5E1',
      crosshairColor: '#64748B',
      crosshairLabelBg: '#E9EFF6',
      upColor: '#0F766E',
      downColor: '#C81E1E',
      volUpColor: 'rgba(15, 118, 110, 0.25)',
      volDownColor: 'rgba(200, 30, 30, 0.25)',
      ema20Color: '#0369A1',
      ema50Color: '#B45309',
      ema200Color: '#7C3AED',
      bbOuterColor: 'rgba(78, 94, 115, 0.55)',
      bbMidColor: 'rgba(78, 94, 115, 0.35)',
      supportColor: 'rgba(15, 118, 110, 0.75)',
      resistanceColor: 'rgba(200, 30, 30, 0.75)',
      rsiColor: '#7C3AED',
      rsiOverboughtColor: 'rgba(200, 30, 30, 0.45)',
      rsiOversoldColor: 'rgba(15, 118, 110, 0.45)',
      macdLineColor: '#0369A1',
      macdSignalColor: '#B45309',
      macdHistUpColor: 'rgba(15, 118, 110, 0.65)',
      macdHistDownColor: 'rgba(200, 30, 30, 0.65)',
      bidLineColor: 'rgba(15, 118, 110, 0.85)',
      askLineColor: 'rgba(200, 30, 30, 0.8)',
    },
  },
  {
    id: 'terminal',
    name: 'Dealing Terminal',
    shortName: 'Terminal',
    description: 'Charcoal · Amber gold',
    colorScheme: 'dark',
    swatches: ['#0B0C0E', '#1C1F26', '#F59E0B'],
    chart: {
      background: '#0B0C0E',
      textColor: '#AEB5C0',
      gridColor: '#17191F',
      borderColor: '#2A2F3A',
      crosshairColor: '#4B5563',
      crosshairLabelBg: '#1C1F26',
      upColor: '#26A69A',
      downColor: '#EF5350',
      volUpColor: 'rgba(38, 166, 154, 0.28)',
      volDownColor: 'rgba(239, 83, 80, 0.28)',
      ema20Color: '#F59E0B',
      ema50Color: '#38BDF8',
      ema200Color: '#C084FC',
      bbOuterColor: 'rgba(140, 149, 164, 0.65)',
      bbMidColor: 'rgba(140, 149, 164, 0.45)',
      supportColor: 'rgba(38, 166, 154, 0.72)',
      resistanceColor: 'rgba(239, 83, 80, 0.72)',
      rsiColor: '#C084FC',
      rsiOverboughtColor: 'rgba(239, 83, 80, 0.5)',
      rsiOversoldColor: 'rgba(38, 166, 154, 0.5)',
      macdLineColor: '#F59E0B',
      macdSignalColor: '#38BDF8',
      macdHistUpColor: 'rgba(38, 166, 154, 0.7)',
      macdHistDownColor: 'rgba(239, 83, 80, 0.7)',
      bidLineColor: 'rgba(38, 166, 154, 0.85)',
      askLineColor: 'rgba(239, 83, 80, 0.75)',
    },
  },
  {
    id: 'emerald',
    name: 'Quant Slate',
    shortName: 'Quant',
    description: 'Deep slate · Mint teal',
    colorScheme: 'dark',
    swatches: ['#071012', '#152529', '#2DD4BF'],
    chart: {
      background: '#071012',
      textColor: '#A0B9BC',
      gridColor: '#101F23',
      borderColor: '#21383D',
      crosshairColor: '#325259',
      crosshairLabelBg: '#152529',
      upColor: '#22C58B',
      downColor: '#F05E5B',
      volUpColor: 'rgba(34, 197, 139, 0.28)',
      volDownColor: 'rgba(240, 94, 91, 0.28)',
      ema20Color: '#2DD4BF',
      ema50Color: '#F2C94C',
      ema200Color: '#A78BFA',
      bbOuterColor: 'rgba(130, 159, 163, 0.65)',
      bbMidColor: 'rgba(130, 159, 163, 0.45)',
      supportColor: 'rgba(34, 197, 139, 0.72)',
      resistanceColor: 'rgba(240, 94, 91, 0.72)',
      rsiColor: '#A78BFA',
      rsiOverboughtColor: 'rgba(240, 94, 91, 0.5)',
      rsiOversoldColor: 'rgba(34, 197, 139, 0.5)',
      macdLineColor: '#2DD4BF',
      macdSignalColor: '#F2C94C',
      macdHistUpColor: 'rgba(34, 197, 139, 0.7)',
      macdHistDownColor: 'rgba(240, 94, 91, 0.7)',
      bidLineColor: 'rgba(34, 197, 139, 0.85)',
      askLineColor: 'rgba(240, 94, 91, 0.75)',
    },
  },
];

const THEME_MAP: Record<ThemeId, ThemeDefinition> = {
  obsidian: THEMES[0]!,
  daylight: THEMES[1]!,
  terminal: THEMES[2]!,
  emerald: THEMES[3]!,
};

export function isThemeId(val: unknown): val is ThemeId {
  return val === 'obsidian' || val === 'daylight' || val === 'terminal' || val === 'emerald';
}

export function getThemeDefinition(id: ThemeId): ThemeDefinition {
  return THEME_MAP[id] ?? THEME_MAP[DEFAULT_THEME_ID];
}

export function loadStoredTheme(): ThemeId {
  if (typeof window === 'undefined') return DEFAULT_THEME_ID;
  try {
    const raw = window.localStorage.getItem(THEME_STORAGE_KEY);
    return isThemeId(raw) ? raw : DEFAULT_THEME_ID;
  } catch {
    return DEFAULT_THEME_ID;
  }
}

export function saveStoredTheme(id: ThemeId): void {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, id);
  } catch {
    // Ignore storage quota or sandbox errors
  }
}

export function applyThemeToDocument(id: ThemeId): void {
  if (typeof document === 'undefined') return;
  try {
    const def = getThemeDefinition(id);
    const root = document.documentElement;
    root.dataset.theme = def.id;
    root.style.colorScheme = def.colorScheme;
    if (def.colorScheme === 'dark') {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
  } catch {
    // Ignore DOM errors in non-browser environments
  }
}
