import {
  ArchitectureZonesSection,
  DemoGuardGridSection,
  KillSwitchShowcaseSection,
  LandingCtaBanner,
  LandingFooter,
  LandingHero,
  LandingNavbar,
  SafetyPillarsSection,
  SecurityFaqSection,
  WorkflowTimelineSection,
  WorkspaceCapabilitiesSection,
} from '@/components/landing';

export function LandingPage() {
  return (
    <div className="flex min-h-screen flex-col bg-canvas text-fg-primary">
      <a
        href="#landing-main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded focus:bg-accent-primary focus:px-3 focus:py-1.5 focus:text-xs focus:font-bold focus:text-on-primary"
      >
        Skip to platform overview
      </a>
      <LandingNavbar />
      <main id="landing-main" tabIndex={-1} className="flex-1 outline-none">
        <LandingHero />
        <WorkspaceCapabilitiesSection />
        <SafetyPillarsSection />
        <KillSwitchShowcaseSection />
        <DemoGuardGridSection />
        <ArchitectureZonesSection />
        <WorkflowTimelineSection />
        <SecurityFaqSection />
        <LandingCtaBanner />
      </main>
      <LandingFooter />
    </div>
  );
}
