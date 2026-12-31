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
    <div className="flex min-h-screen flex-col bg-[#0B0F14] text-[#E6EDF3]">
      <LandingNavbar />
      <main id="landing-main" className="flex-1">
        <LandingHero />
        <SafetyPillarsSection />
        <ArchitectureZonesSection />
        <KillSwitchShowcaseSection />
        <DemoGuardGridSection />
        <WorkspaceCapabilitiesSection />
        <WorkflowTimelineSection />
        <SecurityFaqSection />
        <LandingCtaBanner />
      </main>
      <LandingFooter />
    </div>
  );
}
