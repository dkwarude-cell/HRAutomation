/** @type {import('tailwindcss').Config} */
const token = (name) => `rgb(var(--${name}) / <alpha-value>)`

const config = {
  darkMode: 'class',
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
    './src/lib/**/*.{js,ts,jsx,tsx}',
    './src/hooks/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        // Theme-aware surfaces (see globals.css for light and dark values)
        background: token('bg'),
        sidebar: token('sidebar'),
        card: token('card'),
        elevated: token('elevated'),
        border: token('border'),
        'border-strong': token('border-strong'),
        muted: token('text-3'),
        text: {
          primary: token('text'),
          secondary: token('text-2'),
          muted: token('text-3'),
        },
        brand: {
          DEFAULT: token('brand'),
          strong: token('brand-strong'),
          soft: token('brand-soft'),
        },
        info: token('info'),
        success: token('success'),
        warning: token('warning'),
        danger: token('danger'),
        critical: token('critical'),
        // Fixed purple scale (same in both themes) kept for existing components
        purple: {
          50: '#F5F3FF', 100: '#EDE9FE', 200: '#DDD6FE', 300: '#C4B5FD', 400: '#A78BFA',
          500: '#8B5CF6', 600: '#7C3AED', 700: '#6D28D9', 800: '#5B21B6', 900: '#4C1D95',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        display: ['Poppins', 'Inter', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      boxShadow: {
        card: '0 1px 2px rgb(var(--shadow) / 0.05), 0 8px 24px rgb(var(--shadow) / 0.06)',
        elevated: '0 12px 40px rgb(var(--shadow) / 0.18)',
        brand: '0 0 20px rgb(var(--brand) / 0.25)',
        'brand-lg': '0 0 40px rgb(var(--brand) / 0.35)',
        // legacy names
        purple: '0 0 20px rgb(var(--brand) / 0.3)',
        'purple-lg': '0 0 40px rgb(var(--brand) / 0.4)',
      },
      borderRadius: {
        xl: '0.75rem',
        '2xl': '1rem',
        '3xl': '1.5rem',
      },
      keyframes: {
        'fade-in': { from: { opacity: 0, transform: 'translateY(4px)' }, to: { opacity: 1, transform: 'none' } },
      },
      animation: {
        'fade-in': 'fade-in 180ms ease-out',
      },
    },
  },
  plugins: [],
}

module.exports = config
