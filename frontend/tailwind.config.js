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
        tig: {
          surface: '#090a0f',
          surfaceElevated: '#11131a',
          surfaceCard: '#161922',
          surfaceHighlight: '#1f2330',
          border: '#272b38',
          borderSubtle: '#1d212b',
          borderFocus: '#0284c7',
          primary: '#0284c7',
          primaryHover: '#0369a1',
          primaryLight: 'rgba(2, 132, 199, 0.12)',
          accent: '#10b981',
          accentLight: 'rgba(16, 185, 129, 0.12)',
          warning: '#f59e0b',
          warningLight: 'rgba(245, 158, 11, 0.12)',
          danger: '#ef4444',
          dangerLight: 'rgba(239, 68, 68, 0.12)',
          muted: '#94a3b8',
          subtle: '#64748b',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        'tactile': '0 1px 3px 0 rgba(0, 0, 0, 0.4), 0 1px 2px -1px rgba(0, 0, 0, 0.4)',
        'tactile-lg': '0 10px 25px -5px rgba(0, 0, 0, 0.6), 0 8px 10px -6px rgba(0, 0, 0, 0.6)',
        'glow-primary': '0 0 15px rgba(2, 132, 199, 0.25)',
        'glow-success': '0 0 15px rgba(16, 185, 129, 0.25)',
      }
    },
  },
  plugins: [],
}
