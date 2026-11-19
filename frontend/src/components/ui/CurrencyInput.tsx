import React from 'react';
import { Banknote } from 'lucide-react';
import { formatRupiah, parseRupiah } from '../../utils/formatters';

interface CurrencyInputProps {
  id?: string;
  label?: string;
  value: number;
  onChange: (value: number) => void;
  placeholder?: string;
  min?: number;
  max?: number;
  disabled?: boolean;
  className?: string;
  hint?: string;
  required?: boolean;
}

export const CurrencyInput: React.FC<CurrencyInputProps> = ({
  id,
  label,
  value,
  onChange,
  placeholder = 'Rp 0',
  min,
  max,
  disabled = false,
  className = '',
  hint,
  required = false,
}) => {
  const displayValue = value > 0 ? formatRupiah(value) : '';

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const raw = e.target.value;
    const numeric = parseRupiah(raw);
    onChange(numeric);
  };

  const addAmount = (delta: number) => {
    const nextVal = Math.max(0, (value || 0) + delta);
    onChange(nextVal);
  };

  const isOutOfRange =
    (min !== undefined && value < min && value > 0) ||
    (max !== undefined && value > max);

  return (
    <div className={`space-y-1.5 ${className}`}>
      {label && (
        <div className="flex items-center justify-between">
          <label
            htmlFor={id}
            className="field-label !mb-0"
          >
            {label} {required && <span className="text-[#B91C1C]">*</span>}
          </label>
          {value > 0 && (
            <span className="text-[13px] font-mono text-[#047857] font-semibold">
              {formatRupiah(value)}
            </span>
          )}
        </div>
      )}

      <div className="relative">
        <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[#047857]">
          <Banknote className="w-4 h-4 text-[#047857]" />
        </div>

        <input
          type="text"
          id={id}
          disabled={disabled}
          value={displayValue}
          onChange={handleInputChange}
          placeholder={placeholder}
          inputMode="numeric"
          className={`w-full min-h-[48px] pl-10 pr-4 py-2 rounded-[10px] border text-base font-medium tracking-wide transition-all duration-150 tabular-nums ${
            disabled
              ? 'bg-[#F1F5F9] border-[#E2E8F0] text-[#64748B] cursor-not-allowed'
              : isOutOfRange
              ? 'bg-[#FFFFFF] border-[#FECACA] text-[#B91C1C] focus:ring-[#B91C1C]/20'
              : 'bg-[#FFFFFF] border-[#CBD5E1] hover:border-[#2563EB] text-[#0F172A] focus:border-[#2563EB] focus:outline-none focus:ring-4 focus:ring-[#2563EB]/15'
          }`}
        />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5 pt-0.5 text-sm">
        <div className="flex flex-shrink-0 items-center gap-1.5">
          <button
            type="button"
            disabled={disabled}
            onClick={() => addAmount(1_000_000)}
            className="px-3 min-h-[32px] whitespace-nowrap rounded-full text-[13px] font-semibold bg-[#F1F5F9] hover:bg-[#E2E8F0] text-[#334155] hover:text-[#0F172A] border border-[#E2E8F0] transition-colors shadow-tactile-sm"
          >
            +1 Jt
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => addAmount(2_500_000)}
            className="px-3 min-h-[32px] whitespace-nowrap rounded-full text-[13px] font-semibold bg-[#F1F5F9] hover:bg-[#E2E8F0] text-[#334155] hover:text-[#0F172A] border border-[#E2E8F0] transition-colors shadow-tactile-sm"
          >
            +2.5 Jt
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => addAmount(5_000_000)}
            className="px-3 min-h-[32px] whitespace-nowrap rounded-full text-[13px] font-semibold bg-[#F1F5F9] hover:bg-[#E2E8F0] text-[#334155] hover:text-[#0F172A] border border-[#E2E8F0] transition-colors shadow-tactile-sm"
          >
            +5 Jt
          </button>
        </div>

        {hint && (
          <span className={`text-[13px] ${isOutOfRange ? 'text-[#B91C1C]' : 'text-[#475569]'}`}>
            {hint}
          </span>
        )}
      </div>
    </div>
  );
};
