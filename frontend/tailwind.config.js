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
        pine: {
          50: '#F2F5F3',
          100: '#EBF1EE',
          200: '#D5DFD9',
          300: '#BBE5CD',
          400: '#2D6A4F',
          500: '#1B4938',
          600: '#153A2C',
          700: '#13221C',
          800: '#0F1A15',
          900: '#0A120E',
        },
        sage: {
          canvas: '#F2F5F3',
          workbench: '#FCFDFC',
          elevated: '#EBF1EE',
          inner: '#F5F8F6',
          border: '#D5DFD9',
          borderSubtle: '#E2E9E5',
          borderFocus: '#1B4938',
          textPrimary: '#13221C',
          textSecondary: '#2D4439',
          textMuted: '#385145',
          pinePrimary: '#1B4938',
          pineHover: '#265B46',
          pineSubtle: 'rgba(27, 73, 56, 0.08)',
        },
        tig: {
          surface: '#F2F5F3',              // Pale Chalk Sage Canvas (body)
          surfaceElevated: '#EBF1EE',      // Muted Sage Tint
          surfaceCard: '#FCFDFC',          // Crisp Porcelain Workbench
          surfaceHighlight: '#E8EFEA',
          border: '#D5DFD9',              // Sage Mica Border
          borderSubtle: '#E2E9E5',
          borderFocus: '#1B4938',          // Nordic Pine Focus
          primary: '#1B4938',              // Nordic Pine Accent
          primaryHover: '#265B46',
          primaryLight: 'rgba(27, 73, 56, 0.08)',
          accent: '#1B6C47',
          accentLight: '#EBF6EF',
          warning: '#8A4C05',
          warningLight: '#FEF6E8',
          danger: '#9E2A2B',
          dangerLight: '#FCEBEB',
          muted: '#385145',
          subtle: '#2D4439',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        'tactile': '0 1px 2px rgba(19, 34, 28, 0.04), 0 4px 12px rgba(19, 34, 28, 0.03)',
        'tactile-sm': '0 1px 2px rgba(19, 34, 28, 0.05)',
        'tactile-lg': '0 4px 6px -1px rgba(19, 34, 28, 0.05), 0 16px 32px -4px rgba(19, 34, 28, 0.08)',
        'glow-primary': '0 0 12px rgba(27, 73, 56, 0.2)',
        'glow-success': '0 0 12px rgba(27, 108, 71, 0.2)',
      }
    },
  },
  plugins: [],
}
