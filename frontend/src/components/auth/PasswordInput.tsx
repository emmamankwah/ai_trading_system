import { useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';

interface PasswordInputProps {
  id: string;
  name?: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  autoComplete?: string;
  required?: boolean;
  disabled?: boolean;
  invalid?: boolean;
  describedBy?: string;
}

export function PasswordInput({
  id,
  name,
  value,
  onChange,
  placeholder,
  autoComplete,
  required = false,
  disabled = false,
  invalid = false,
  describedBy,
}: PasswordInputProps) {
  const [visible, setVisible] = useState(false);
  const [capsLockOn, setCapsLockOn] = useState(false);

  return (
    <div className="space-y-1">
      <div className="relative">
        <input
          id={id}
          name={name}
          type={visible ? 'text' : 'password'}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyUp={(e) => setCapsLockOn(e.getModifierState('CapsLock'))}
          onKeyDown={(e) => setCapsLockOn(e.getModifierState('CapsLock'))}
          placeholder={placeholder}
          autoComplete={autoComplete}
          required={required}
          disabled={disabled}
          aria-invalid={invalid || undefined}
          aria-describedby={describedBy}
          className={`w-full rounded-md border bg-canvas px-3 py-2 pr-10 text-sm text-fg-primary placeholder:text-fg-muted transition-colors disabled:opacity-50 ${
            invalid
              ? 'border-gov-negative focus:border-gov-negative'
              : 'border-hairline hover:border-border-strong focus:border-accent-sky'
          }`}
        />
        <button
          type="button"
          onClick={() => setVisible((prev) => !prev)}
          aria-label={visible ? 'Hide password' : 'Show password'}
          className="absolute inset-y-0 right-0 flex items-center px-2.5 text-fg-muted transition-colors hover:text-fg-primary"
        >
          {visible ? <EyeOff className="h-4 w-4" aria-hidden="true" /> : <Eye className="h-4 w-4" aria-hidden="true" />}
        </button>
      </div>
      {capsLockOn && (
        <p className="text-[11px] font-medium text-gov-warning">Caps Lock is currently enabled.</p>
      )}
    </div>
  );
}
