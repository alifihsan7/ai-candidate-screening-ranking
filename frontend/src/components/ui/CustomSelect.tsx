import React, { useState, useRef, useEffect } from 'react';
import { ChevronDown, Check } from 'lucide-react';

export interface Option {
  value: string;
  label: string;
  description?: string;
  badge?: string;
}

interface CustomSelectProps {
  id?: string;
  label?: string;
  options: Option[];
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  disabled?: boolean;
  className?: string;
  hint?: string;
}

export const CustomSelect: React.FC<CustomSelectProps> = ({
  id,
  label,
  options,
  value,
  onChange,
  placeholder = 'Pilih...',
  disabled = false,
  className = '',
  hint,
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [highlightedIndex, setHighlightedIndex] = useState<number>(-1);
  const containerRef = useRef<HTMLDivElement>(null);
  const listRef = useRef<HTMLUListElement>(null);

  const selectedOption = options.find((opt) => opt.value === value);

  useEffect(() => {
    const handleOutsideClick = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, []);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (disabled) return;

    if (!isOpen) {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp' || e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        setIsOpen(true);
        const idx = options.findIndex((opt) => opt.value === value);
        setHighlightedIndex(idx >= 0 ? idx : 0);
      }
      return;
    }

    if (e.key === 'Escape') {
      e.preventDefault();
      setIsOpen(false);
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      setHighlightedIndex((prev) => (prev < options.length - 1 ? prev + 1 : 0));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setHighlightedIndex((prev) => (prev > 0 ? prev - 1 : options.length - 1));
    } else if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      if (highlightedIndex >= 0 && highlightedIndex < options.length) {
        onChange(options[highlightedIndex].value);
        setIsOpen(false);
      }
    }
  };

  useEffect(() => {
    if (isOpen && highlightedIndex >= 0 && listRef.current) {
      const activeEl = listRef.current.children[highlightedIndex] as HTMLElement;
      if (activeEl) {
        activeEl.scrollIntoView({ block: 'nearest' });
      }
    }
  }, [highlightedIndex, isOpen]);

  return (
    <div className={`relative ${className}`} ref={containerRef}>
      {label && (
        <label
          htmlFor={id}
          className="field-label"
        >
          {label}
        </label>
      )}

      <button
        type="button"
        id={id}
        disabled={disabled}
        onClick={() => !disabled && setIsOpen(!isOpen)}
        onKeyDown={handleKeyDown}
        aria-haspopup="listbox"
        aria-expanded={isOpen}
        className={`w-full min-h-[48px] flex items-center justify-between gap-2 px-3.5 py-2 rounded-[10px] border text-base font-medium transition-all duration-150 text-left ${
          disabled
            ? 'bg-[#F1F5F9] border-[#E2E8F0] text-[#64748B] cursor-not-allowed'
            : isOpen
            ? 'bg-[#FFFFFF] border-[#2563EB] ring-4 ring-[#2563EB]/15 text-[#0F172A]'
            : 'bg-[#FFFFFF] border-[#CBD5E1] hover:border-[#2563EB] text-[#0F172A] hover:bg-[#F8FAFC]'
        }`}
      >
        <span className="truncate">
          {selectedOption ? (
            <span className="flex items-center gap-2">
              <span className="text-[#0F172A] font-semibold">{selectedOption.label}</span>
              {selectedOption.badge && (
                <span className="text-[13px] px-1.5 py-0.5 rounded bg-[#ECFDF5] text-[#047857] border border-[#A7F3D0] font-mono font-medium">
                  {selectedOption.badge}
                </span>
              )}
            </span>
          ) : (
            <span className="text-[#64748B]">{placeholder}</span>
          )}
        </span>
        <ChevronDown
          className={`w-4 h-4 text-[#475569] transition-transform duration-200 flex-shrink-0 ${
            isOpen ? 'rotate-180 text-[#2563EB]' : ''
          }`}
        />
      </button>

      {hint && <p className="mt-1 text-sm text-[#475569]">{hint}</p>}

      {isOpen && (
        <ul
          ref={listRef}
          role="listbox"
          tabIndex={-1}
          className="absolute z-50 mt-1.5 max-h-60 w-full overflow-auto rounded-xl border border-[#E2E8F0] bg-[#FFFFFF] p-1 text-[15px] shadow-tactile-lg focus:outline-none"
        >
          {options.length === 0 ? (
            <li className="px-3 py-2 text-sm text-[#64748B] italic">Tidak ada opsi</li>
          ) : (
            options.map((option, idx) => {
              const isSelected = option.value === value;
              const isHighlighted = idx === highlightedIndex;

              return (
                <li
                  key={option.value}
                  role="option"
                  aria-selected={isSelected}
                  onClick={() => {
                    onChange(option.value);
                    setIsOpen(false);
                  }}
                  onMouseEnter={() => setHighlightedIndex(idx)}
                  className={`group flex items-center justify-between gap-2 px-3 py-2.5 min-h-[44px] rounded-lg cursor-pointer transition-colors duration-100 ${
                    isSelected
                      ? 'bg-[#EFF6FF] text-[#1D4ED8] font-bold'
                      : isHighlighted
                      ? 'bg-[#F8FAFC] text-[#0F172A]'
                      : 'text-[#0F172A] hover:bg-[#F8FAFC]'
                  }`}
                >
                  <div className="flex flex-col min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="truncate">{option.label}</span>
                      {option.badge && (
                        <span className="text-[13px] px-1.5 py-0.5 rounded bg-[#F1F5F9] text-[#334155] border border-[#E2E8F0] font-mono">
                          {option.badge}
                        </span>
                      )}
                    </div>
                    {option.description && (
                      <span className="text-sm text-[#475569] truncate">{option.description}</span>
                    )}
                  </div>
                  {isSelected && (
                    <Check className="w-4 h-4 text-[#047857] flex-shrink-0" />
                  )}
                </li>
              );
            })
          )}
        </ul>
      )}
    </div>
  );
};
