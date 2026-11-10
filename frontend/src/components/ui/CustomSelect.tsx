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
  placeholder = 'Pilih opsi...',
  disabled = false,
  className = '',
  hint,
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [highlightedIndex, setHighlightedIndex] = useState<number>(-1);
  const containerRef = useRef<HTMLDivElement>(null);
  const listRef = useRef<HTMLUListElement>(null);

  const selectedOption = options.find((opt) => opt.value === value);

  // Close on outside click
  useEffect(() => {
    const handleOutsideClick = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, []);

  // Keyboard navigation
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
          className="block text-xs font-semibold uppercase tracking-wider text-[#13221C] mb-1.5"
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
        className={`w-full flex items-center justify-between gap-2 px-3.5 py-2.5 rounded-lg border text-sm font-medium transition-all duration-150 text-left ${
          disabled
            ? 'bg-[#EBF1EE] border-[#D5DFD9] text-[#768F83] cursor-not-allowed'
            : isOpen
            ? 'bg-[#FCFDFC] border-[#1B4938] ring-2 ring-[#1B4938]/15 text-[#13221C] shadow-tactile'
            : 'bg-[#FCFDFC] border-[#D5DFD9] hover:border-[#1B4938] text-[#13221C] hover:bg-[#F5F8F6] shadow-tactile-sm'
        }`}
      >
        <span className="truncate">
          {selectedOption ? (
            <span className="flex items-center gap-2">
              <span className="text-[#13221C] font-semibold">{selectedOption.label}</span>
              {selectedOption.badge && (
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#EBF6EF] text-[#124B2E] border border-[#BBE5CD] font-mono font-medium">
                  {selectedOption.badge}
                </span>
              )}
            </span>
          ) : (
            <span className="text-[#768F83]">{placeholder}</span>
          )}
        </span>
        <ChevronDown
          className={`w-4 h-4 text-[#385145] transition-transform duration-200 flex-shrink-0 ${
            isOpen ? 'rotate-180 text-[#1B4938]' : ''
          }`}
        />
      </button>

      {hint && <p className="mt-1 text-xs text-[#385145]">{hint}</p>}

      {isOpen && (
        <ul
          ref={listRef}
          role="listbox"
          tabIndex={-1}
          className="absolute z-50 mt-1.5 max-h-60 w-full overflow-auto rounded-lg border border-[#D5DFD9] bg-[#FCFDFC] p-1 text-sm shadow-tactile-lg focus:outline-none"
        >
          {options.length === 0 ? (
            <li className="px-3 py-2 text-xs text-[#768F83] italic">Tidak ada opsi</li>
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
                  className={`group flex items-center justify-between gap-2 px-3 py-2 rounded-md cursor-pointer transition-colors duration-100 ${
                    isSelected
                      ? 'bg-[#EBF6EF] text-[#124B2E] font-bold'
                      : isHighlighted
                      ? 'bg-[#F5F8F6] text-[#13221C]'
                      : 'text-[#13221C] hover:bg-[#F5F8F6]'
                  }`}
                >
                  <div className="flex flex-col min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="truncate">{option.label}</span>
                      {option.badge && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#EBF1EE] text-[#2D4439] border border-[#D5DFD9] font-mono">
                          {option.badge}
                        </span>
                      )}
                    </div>
                    {option.description && (
                      <span className="text-xs text-[#385145] truncate">{option.description}</span>
                    )}
                  </div>
                  {isSelected && (
                    <Check className="w-4 h-4 text-[#1B6C47] flex-shrink-0" />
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
