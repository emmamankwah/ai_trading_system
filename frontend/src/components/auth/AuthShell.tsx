import type { ReactNode } from 'react';
import { AuthSecuritySidebar } from '@/components/auth/AuthSecuritySidebar';
import { BrandMark } from '@/components/auth/BrandMark';
import { DemoSafetyStrip } from '@/components/auth/DemoSafetyStrip';

interface AuthShellProps {
  title: string;
  subtitle: string;
  headerRightLabel?: string;
  stepIndicator?: ReactNode;
  children: ReactNode;
  footer?: ReactNode;
}

export function AuthShell({
  title,
  subtitle,
  headerRightLabel,
  stepIndicator,
  children,
  footer,
}: AuthShellProps) {
  return (
    <div className="flex min-h-screen flex-col bg-[#0B0F14] bg-terminal-grid bg-hero-glow text-[#E6EDF3]">
      <DemoSafetyStrip rightLabel={headerRightLabel} />

      <main className="mx-auto flex w-full max-w-6xl flex-1 items-center px-4 py-10 sm:px-6">
        <div className="grid w-full grid-cols-1 gap-8 lg:grid-cols-2 lg:items-stretch">
          <AuthSecuritySidebar />

          <section className="mx-auto flex w-full max-w-md flex-col justify-center rounded-xl border border-[#2A3444] bg-[#121821]/95 p-6 shadow-2xl sm:p-8">
            <div className="mb-5 lg:hidden">
              <BrandMark compact />
            </div>

            {stepIndicator && <div className="mb-5">{stepIndicator}</div>}

            <header className="mb-6 space-y-1.5">
              <h1 className="text-xl font-bold tracking-tight text-[#E6EDF3]">{title}</h1>
              <p className="text-xs leading-relaxed text-[#9AA7B4]">{subtitle}</p>
            </header>

            {children}

            {footer && <div className="mt-6 border-t border-[#2A3444] pt-4 text-xs text-[#9AA7B4]">{footer}</div>}
          </section>
        </div>
      </main>
    </div>
  );
}
