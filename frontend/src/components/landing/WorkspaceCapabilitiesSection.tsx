import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';
import { WORKSPACE_MODULES } from '@/data/landingContent';

export function WorkspaceCapabilitiesSection() {
  return (
    <section id="workspace" className="border-b border-[#2A3444] py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="max-w-2xl space-y-2">
          <p className="text-xs font-bold uppercase tracking-wider text-[#58A6FF]">
            Dashboard Modules
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-[#E6EDF3] sm:text-3xl">
            Every view built for operational clarity
          </h2>
          <p className="text-sm leading-relaxed text-[#9AA7B4]">
            Direct navigation across Command Center, FX Trader Workspace, Risk Console, Order
            Lifecycle, Agent Monitor, and System Audit screens.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
          {WORKSPACE_MODULES.map((mod) => (
            <Link
              key={mod.route}
              to={mod.route}
              className="group flex flex-col justify-between rounded-lg border border-[#2A3444] bg-[#121821] p-5 transition-colors hover:border-[#58A6FF]/60"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-mono-num text-[11px] font-semibold text-[#58A6FF]">
                    {mod.route}
                  </span>
                  <ArrowUpRight
                    className="h-4 w-4 text-[#7D8A99] transition-colors group-hover:text-[#58A6FF]"
                    aria-hidden="true"
                  />
                </div>
                <h3 className="text-base font-bold text-[#E6EDF3]">{mod.title}</h3>
                <p className="text-xs leading-relaxed text-[#9AA7B4]">{mod.description}</p>
              </div>
              <p className="mt-4 text-[11px] font-medium text-[#7D8A99]">{mod.statusNote}</p>
            </Link>
          ))}
        </div>
      </div>
    </section>
  );
}
