import { useEffect, useRef, useState } from 'react';
import { Check, ChevronDown, Palette } from 'lucide-react';
import { getThemeDefinition, THEMES } from '@/lib/themes';
import { useAppStore } from '@/stores/appStore';

interface ThemeSwitcherProps {
  compact?: boolean;
}

export function ThemeSwitcher({ compact = false }: ThemeSwitcherProps) {
  const theme = useAppStore((s) => s.theme);
  const setTheme = useAppStore((s) => s.setTheme);
  const [open, setOpen] = useState(false);

  const rootRef = useRef<HTMLDivElement | null>(null);
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const activeTheme = getThemeDefinition(theme);

  useEffect(() => {
    if (!open) return;

    function handleMouseDown(e: MouseEvent) {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }

    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        setOpen(false);
        triggerRef.current?.focus();
      }
    }

    document.addEventListener('mousedown', handleMouseDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handleMouseDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [open]);

  return (
    <div ref={rootRef} className="relative shrink-0">
      <button
        ref={triggerRef}
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={`Switch theme (current: ${activeTheme.name})`}
        title={`Theme: ${activeTheme.name}`}
        onClick={() => setOpen((prev) => !prev)}
        className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded border border-hairline bg-surface-1 px-2 text-xs font-medium whitespace-nowrap text-fg-primary transition-colors hover:border-accent-sky/60 hover:bg-surface-2"
      >
        <Palette className="h-3.5 w-3.5 shrink-0 text-accent-sky" aria-hidden="true" />
        <span
          className="h-2.5 w-2.5 shrink-0 rounded-full border border-border-strong"
          style={{ backgroundColor: activeTheme.swatches[2] }}
          aria-hidden="true"
        />
        <span className={compact ? 'hidden 2xl:inline' : 'hidden sm:inline'}>
          {activeTheme.shortName}
        </span>
        <ChevronDown
          className={`h-3 w-3 shrink-0 text-fg-muted transition-transform ${open ? 'rotate-180' : ''}`}
          aria-hidden="true"
        />
      </button>

      {open && (
        <div
          role="menu"
          aria-label="Select desk theme"
          className="absolute top-full right-0 z-50 mt-1.5 w-64 rounded-lg border border-hairline bg-surface-1 p-1.5 shadow-2xl"
        >
          <div className="px-2 py-1 text-[11px] font-semibold uppercase tracking-wider text-fg-muted">
            Desk Theme
          </div>
          <div className="space-y-0.5">
            {THEMES.map((item) => {
              const isActive = item.id === theme;
              return (
                <button
                  key={item.id}
                  type="button"
                  role="menuitemradio"
                  aria-checked={isActive}
                  onClick={() => {
                    setTheme(item.id);
                    setOpen(false);
                    triggerRef.current?.focus();
                  }}
                  className={`flex w-full items-center gap-2.5 rounded-md px-2 py-2 text-left transition-colors ${
                    isActive
                      ? 'bg-surface-2 text-fg-primary'
                      : 'text-fg-secondary hover:bg-surface-2/70 hover:text-fg-primary'
                  }`}
                >
                  <span className="flex shrink-0 items-center -space-x-1" aria-hidden="true">
                    {item.swatches.map((hex, idx) => (
                      <span
                        key={`${item.id}-${idx}`}
                        className="h-4 w-4 rounded-full border border-hairline"
                        style={{ backgroundColor: hex }}
                      />
                    ))}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-xs font-semibold text-fg-primary">
                      {item.name}
                    </span>
                    <span className="block truncate text-[11px] text-fg-muted">
                      {item.description}
                    </span>
                  </span>
                  {isActive && (
                    <Check className="h-3.5 w-3.5 shrink-0 text-accent-sky" aria-hidden="true" />
                  )}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
