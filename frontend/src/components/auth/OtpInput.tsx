import type { ClipboardEvent, KeyboardEvent } from 'react';
import { useRef } from 'react';
import { sanitizeOtpDigits } from '@/lib/authValidation';

interface OtpInputProps {
  value: string;
  onChange: (value: string) => void;
  length?: number;
  disabled?: boolean;
  invalid?: boolean;
  autoFocus?: boolean;
}

export function OtpInput({
  value,
  onChange,
  length = 6,
  disabled = false,
  invalid = false,
  autoFocus = true,
}: OtpInputProps) {
  const inputRefs = useRef<Array<HTMLInputElement | null>>([]);
  const digits = sanitizeOtpDigits(value, length);

  function focusIndex(index: number) {
    const clamped = Math.max(0, Math.min(length - 1, index));
    inputRefs.current[clamped]?.focus();
  }

  function handleChange(index: number, raw: string) {
    const cleaned = sanitizeOtpDigits(raw, length);
    if (!cleaned) {
      const next = digits.split('');
      next[index] = '';
      onChange(next.join('').slice(0, length));
      return;
    }
    const next = digits.padEnd(length, ' ').split('');
    next[index] = cleaned[cleaned.length - 1] ?? '';
    const merged = next.map((ch) => (ch === ' ' ? '' : ch)).join('');
    onChange(sanitizeOtpDigits(merged, length));
    if (index < length - 1) {
      focusIndex(index + 1);
    }
  }

  function handleKeyDown(index: number, e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Backspace') {
      e.preventDefault();
      const chars = Array.from({ length }, (_, idx) => digits[idx] ?? '');
      if (chars[index]) {
        chars[index] = '';
        onChange(chars.join(''));
      } else if (index > 0) {
        chars[index - 1] = '';
        onChange(chars.join(''));
        focusIndex(index - 1);
      }
      return;
    }
    if (e.key === 'ArrowLeft' && index > 0) {
      e.preventDefault();
      focusIndex(index - 1);
    } else if (e.key === 'ArrowRight' && index < length - 1) {
      e.preventDefault();
      focusIndex(index + 1);
    } else if (e.key === 'Home') {
      e.preventDefault();
      focusIndex(0);
    } else if (e.key === 'End') {
      e.preventDefault();
      focusIndex(length - 1);
    }
  }

  function handlePaste(e: ClipboardEvent<HTMLInputElement>) {
    e.preventDefault();
    const pasted = sanitizeOtpDigits(e.clipboardData.getData('text'), length);
    if (!pasted) return;
    onChange(pasted);
    focusIndex(Math.min(pasted.length, length - 1));
  }

  return (
    <div className="flex items-center justify-between gap-2" role="group" aria-label="6-digit verification code">
      {Array.from({ length }, (_, index) => (
        <input
          key={index}
          ref={(el) => {
            inputRefs.current[index] = el;
          }}
          type="text"
          inputMode="numeric"
          autoComplete={index === 0 ? 'one-time-code' : 'off'}
          autoFocus={autoFocus && index === 0}
          maxLength={1}
          disabled={disabled}
          aria-label={`Digit ${index + 1} of ${length}`}
          aria-invalid={invalid || undefined}
          value={digits[index] ?? ''}
          onChange={(e) => handleChange(index, e.target.value)}
          onKeyDown={(e) => handleKeyDown(index, e)}
          onPaste={handlePaste}
          className={`font-mono-num h-12 w-full max-w-[3.25rem] rounded-md border bg-canvas text-center text-lg font-bold text-fg-primary transition-colors disabled:opacity-50 ${
            invalid
              ? 'border-gov-negative focus:border-gov-negative'
              : 'border-hairline hover:border-border-strong focus:border-accent-sky'
          }`}
        />
      ))}
    </div>
  );
}
