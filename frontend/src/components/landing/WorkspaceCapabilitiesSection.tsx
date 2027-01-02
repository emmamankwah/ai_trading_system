import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';
import { WORKSPACE_MODULES } from '@/data/landingContent';

export function WorkspaceCapabilitiesSection() {
  return (
    <section id="workspace" className="border-b border-hairline py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="max-w-2xl space-y-2">
          <p className="text-xs font-bold uppercase tracking-wider text-accent-sky">
            Dashboard Modules
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-fg-primary sm:text-3xl">
            Every view built for operational clarity
          </h2>
          <p className="text-sm leading-relaxed text-fg-secondary">
            Direct navigation across Command Center, FX Trader Workspace, Risk Console, Order
            Lifecycle, Agent Monitor, and System Audit screens.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
          {WORKSPACE_MODULES.map((mod) => (
            <Link
              key={mod.route}
              to={mod.route}
              className="group flex flex-col justify-between rounded-lg border border-hairline bg-surface-1 p-5 transition-colors hover:border-accent-sky/60"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-mono-num text-[11px] font-semibold text-accent-sky">
                    {mod.route}
                  </span>
                  <ArrowUpRight
                    className="h-4 w-4 text-fg-muted transition-colors group-hover:text-accent-sky"
                    aria-hidden="true"
                  />
                </div>
                <h3 className="text-base font-bold text-fg-primary">{mod.title}</h3>
                <p className="text-xs leading-relaxed text-fg-secondary">{mod.description}</p>
              </div>
              <p className="mt-4 text-[11px] font-medium text-fg-muted">{mod.statusNote}</p>
            </Link>
          ))}
        </div>
      </div>
    </section>
  );
}
