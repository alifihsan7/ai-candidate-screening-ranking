import React, { useState, useEffect } from 'react';
import { Banknote } from 'lucide-react';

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

export const formatRupiah = (val: number): string => {
  if (isNaN(val) || val === null || val === undefined) return '';
  return new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency: 'IDR',
    maximumFractionDigits: 0,
  }).format(val);
};

export const parseRupiah = (str: string): number => {
  const digitsOnly = str.replace(/[^\d]/g, '');
  if (!digitsOnly) return 0;
  return parseInt(digitsOnly, 10);
};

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
  const [displayValue, setDisplayValue] = useState<string>(() =>
    value > 0 ? formatRupiah(value) : ''
  );

  useEffect(() => {
    setDisplayValue(value > 0 ? formatRupiah(value) : '');
  }, [value]);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const raw = e.target.value;
    const numeric = parseRupiah(raw);
    onChange(numeric);
    setDisplayValue(numeric > 0 ? formatRupiah(numeric) : '');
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
            className="block text-xs font-semibold uppercase tracking-wider text-slate-300"
          >
            {label} {required && <span className="text-rose-400">*</span>}
          </label>
          {value > 0 && (
            <span className="text-[11px] font-mono text-sky-400">
              {formatRupiah(value)}
            </span>
          )}
        </div>
      )}

      <div className="relative">
        <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
          <Banknote className="w-4 h-4 text-emerald-400" />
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
              ? 'bg-slate-900/40 border-slate-800 text-slate-600 cursor-not-allowed'
              : isOutOfRange
              ? 'bg-tig-surfaceElevated border-rose-500/80 text-rose-300 focus:ring-rose-500/20'
              : 'bg-tig-surfaceCard border-slate-700/80 hover:border-slate-600 text-slate-100 focus:border-sky-500 focus:ring-2 focus:ring-sky-500/20 shadow-sm'
          }`}
        />
      </div>

      <div className="flex items-center justify-between pt-0.5 text-xs">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            disabled={disabled}
            onClick={() => addAmount(1_000_000)}
            className="px-2 py-0.5 rounded text-[11px] font-mono font-medium bg-slate-800/80 hover:bg-slate-700 text-slate-300 hover:text-white border border-slate-700 transition-colors"
          >
            +1 Jt
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => addAmount(2_500_000)}
            className="px-2 py-0.5 rounded text-[11px] font-mono font-medium bg-slate-800/80 hover:bg-slate-700 text-slate-300 hover:text-white border border-slate-700 transition-colors"
          >
            +2.5 Jt
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => addAmount(5_000_000)}
            className="px-2 py-0.5 rounded text-[11px] font-mono font-medium bg-slate-800/80 hover:bg-slate-700 text-slate-300 hover:text-white border border-slate-700 transition-colors"
          >
            +5 Jt
          </button>
        </div>

        {hint && (
          <span className={`text-[11px] ${isOutOfRange ? 'text-rose-400' : 'text-slate-400'}`}>
            {hint}
          </span>
        )}
      </div>
    </div>
  );
};
