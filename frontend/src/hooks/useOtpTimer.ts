import { useCallback, useEffect, useState } from 'react';

export function formatCountdown(totalSeconds: number): string {
  const clamped = Math.max(0, Math.floor(totalSeconds));
  const mins = Math.floor(clamped / 60);
  const secs = clamped % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

export function useOtpTimer(initialExpirySeconds: number, initialCooldownSeconds: number) {
  const [expiresIn, setExpiresIn] = useState(Math.max(0, initialExpirySeconds));
  const [cooldownIn, setCooldownIn] = useState(Math.max(0, initialCooldownSeconds));

  useEffect(() => {
    const id = window.setInterval(() => {
      setExpiresIn((prev) => (prev > 0 ? prev - 1 : 0));
      setCooldownIn((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(id);
  }, []);

  const resetTimers = useCallback((nextExpiry: number, nextCooldown: number) => {
    setExpiresIn(Math.max(0, nextExpiry));
    setCooldownIn(Math.max(0, nextCooldown));
  }, []);

  return {
    expiresIn,
    cooldownIn,
    isExpired: expiresIn === 0,
    canResend: cooldownIn === 0,
    formattedExpiry: formatCountdown(expiresIn),
    formattedCooldown: formatCountdown(cooldownIn),
    resetTimers,
  };
}
