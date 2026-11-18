import React, { useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';

interface PasswordInputProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'type'> {
  invalid?: boolean;
  ref?: React.Ref<HTMLInputElement>;
}

/** Kolom kata sandi dengan tombol tampilkan/sembunyikan. */
export const PasswordInput: React.FC<PasswordInputProps> = ({ invalid, className = '', ref, ...props }) => {
  const [visible, setVisible] = useState(false);
  return (
    <div className="relative">
      <input
        {...props}
        ref={ref}
        type={visible ? 'text' : 'password'}
        aria-invalid={invalid || undefined}
        className={`${className} !pr-[52px]`}
      />
      <button
        type="button"
        onClick={() => setVisible((v) => !v)}
        aria-label={visible ? 'Sembunyikan kata sandi' : 'Tampilkan kata sandi'}
        aria-pressed={visible}
        className="absolute top-0.5 right-0.5 w-11 h-11 rounded-lg flex items-center justify-center text-slate-600 hover:text-slate-900"
      >
        {visible ? <EyeOff aria-hidden="true" className="w-[18px] h-[18px]" /> : <Eye aria-hidden="true" className="w-[18px] h-[18px]" />}
      </button>
    </div>
  );
};
