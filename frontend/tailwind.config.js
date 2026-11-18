/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        // Pita header: biru tua untuk pelamar, hampir hitam untuk Recruiter
        navy: { applicant: '#0B1B3F', recruiter: '#0B1220' },
        accent: { DEFAULT: '#2563EB', hover: '#1D4ED8', soft: '#EFF6FF' },
        band: { high: '#10B981', mid: '#F59E0B', low: '#EF4444' },
        canvas: '#F6F8FB',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        display: ['"Plus Jakarta Sans"', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Consolas', 'monospace'],
      },
      boxShadow: {
        'tactile': '0 12px 32px -18px rgba(15, 23, 42, 0.25)',
        'tactile-sm': '0 2px 6px rgba(15, 23, 42, 0.06)',
        'tactile-lg': '0 24px 48px -16px rgba(15, 23, 42, 0.28)',
        'card': '0 16px 36px -24px rgba(15, 23, 42, 0.35)',
      },
    },
  },
  plugins: [],
}
