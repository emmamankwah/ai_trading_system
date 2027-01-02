import type { ReactNode } from 'react';

interface FormFieldProps {
  id: string;
  label: string;
  error?: string;
  hint?: string;
  required?: boolean;
  rightSlot?: ReactNode;
  children: ReactNode;
}

export function FormField({
  id,
  label,
  error,
  hint,
  required = false,
  rightSlot,
  children,
}: FormFieldProps) {
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between gap-2">
        <label htmlFor={id} className="text-xs font-medium text-fg-secondary">
          {label}
          {required && (
            <span className="ml-1 text-gov-negative" aria-hidden="true">
              *
            </span>
          )}
        </label>
        {rightSlot}
      </div>
      {children}
      {error ? (
        <p id={`${id}-error`} role="alert" className="text-[11px] font-medium text-gov-negative">
          {error}
        </p>
      ) : hint ? (
        <p id={`${id}-hint`} className="text-[11px] text-fg-muted">
          {hint}
        </p>
      ) : null}
    </div>
  );
}
