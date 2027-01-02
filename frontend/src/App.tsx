import { Route, Routes } from 'react-router-dom';
import { Layout } from '@/components/Layout';
import { AnalyticsPage } from '@/pages/AnalyticsPage';
import { ForgotPasswordPage } from '@/pages/ForgotPasswordPage';
import { IntelligencePage } from '@/pages/IntelligencePage';
import { LandingPage } from '@/pages/LandingPage';
import { LoginPage } from '@/pages/LoginPage';
import { MarketsPage } from '@/pages/MarketsPage';
import { OtpVerifyPage } from '@/pages/OtpVerifyPage';
import { OverviewPage } from '@/pages/OverviewPage';
import { PositionsPage } from '@/pages/PositionsPage';
import { RiskPage } from '@/pages/RiskPage';
import { SignupPage } from '@/pages/SignupPage';
import { SystemPage } from '@/pages/SystemPage';

export function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/signup" element={<SignupPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/verify-otp" element={<OtpVerifyPage />} />
      <Route path="/otp" element={<OtpVerifyPage />} />
      <Route element={<Layout />}>
        <Route path="/overview" element={<OverviewPage />} />
        <Route path="/markets" element={<MarketsPage />} />
        <Route path="/intelligence" element={<IntelligencePage />} />
        <Route path="/risk" element={<RiskPage />} />
        <Route path="/positions" element={<PositionsPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/system" element={<SystemPage />} />
        <Route
          path="*"
          element={
            <div className="rounded-md border border-hairline bg-surface-1 p-6 text-sm text-fg-secondary">
              404 — Route not found. Use the side navigation to return to Command Center.
            </div>
          }
        />
      </Route>
    </Routes>
  );
}
