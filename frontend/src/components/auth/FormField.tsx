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
        <label htmlFor={id} className="text-xs font-medium text-[#9AA7B4]">
          {label}
          {required && (
            <span className="ml-1 text-[#F85149]" aria-hidden="true">
              *
            </span>
          )}
        </label>
        {rightSlot}
      </div>
      {children}
      {error ? (
        <p id={`${id}-error`} role="alert" className="text-[11px] font-medium text-[#F85149]">
          {error}
        </p>
      ) : hint ? (
        <p id={`${id}-hint`} className="text-[11px] text-[#7D8A99]">
          {hint}
        </p>
      ) : null}
    </div>
  );
}
