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
            className="block text-xs font-semibold uppercase tracking-wider text-[#13221C]"
          >
            {label} {required && <span className="text-[#8C1819]">*</span>}
          </label>
          {value > 0 && (
            <span className="text-[11px] font-mono text-[#1B6C47] font-semibold">
              {formatRupiah(value)}
            </span>
          )}
        </div>
      )}

      <div className="relative">
        <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[#1B6C47]">
          <Banknote className="w-4 h-4 text-[#1B6C47]" />
        </div>

        <input
          type="text"
          id={id}
          disabled={disabled}
          value={displayValue}
          onChange={handleInputChange}
          placeholder={placeholder}
          inputMode="numeric"
          className={`w-full pl-10 pr-4 py-2.5 rounded-lg border text-sm font-mono font-medium tracking-wide transition-all duration-150 tabular-nums ${
            disabled
              ? 'bg-[#EBF1EE] border-[#D5DFD9] text-[#768F83] cursor-not-allowed'
              : isOutOfRange
              ? 'bg-[#FCFDFC] border-[#F6C1C1] text-[#8C1819] focus:ring-[#8C1819]/20'
              : 'bg-[#FCFDFC] border-[#D5DFD9] hover:border-[#1B4938] text-[#13221C] focus:border-[#1B4938] focus:ring-2 focus:ring-[#1B4938]/15 shadow-tactile-sm'
          }`}
        />
      </div>

      <div className="flex items-center justify-between pt-0.5 text-xs">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            disabled={disabled}
            onClick={() => addAmount(1_000_000)}
            className="px-2 py-0.5 rounded text-[11px] font-mono font-semibold bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#2D4439] hover:text-[#13221C] border border-[#D5DFD9] transition-colors shadow-tactile-sm"
          >
            +1 Jt
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => addAmount(2_500_000)}
            className="px-2 py-0.5 rounded text-[11px] font-mono font-semibold bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#2D4439] hover:text-[#13221C] border border-[#D5DFD9] transition-colors shadow-tactile-sm"
          >
            +2.5 Jt
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => addAmount(5_000_000)}
            className="px-2 py-0.5 rounded text-[11px] font-mono font-semibold bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#2D4439] hover:text-[#13221C] border border-[#D5DFD9] transition-colors shadow-tactile-sm"
          >
            +5 Jt
          </button>
        </div>

        {hint && (
          <span className={`text-[11px] ${isOutOfRange ? 'text-[#8C1819]' : 'text-[#385145]'}`}>
            {hint}
          </span>
        )}
      </div>
    </div>
  );
};
