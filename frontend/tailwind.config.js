/** @type {import('tailwindcss').Config} */
const config = {
    darkMode: 'class',
    content: [
        './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
        './src/components/**/*.{js,ts,jsx,tsx,mdx}',
        './src/app/**/*.{js,ts,jsx,tsx,mdx}',
    ],
    theme: {
        extend: {
            colors: {
                background: '#0D0B1F',
                sidebar: '#0A0820',
                card: '#13102E',
                elevated: '#1C1840',
                border: '#2A2550',
                muted: '#3D3868',
                purple: {
                    50: '#F5F3FF',
                    100: '#EDE9FE',
                    200: '#DDD6FE',
                    300: '#C4B5FD',
                    400: '#A78BFA',
                    500: '#8B5CF6',
                    600: '#7C3AED',
                    700: '#6D28D9',
                    800: '#5B21B6',
                    900: '#4C1D95',
                },
                pink: {
                    500: '#EC4899',
                    600: '#DB2777',
                },
                cyan: {
                    400: '#22D3EE',
                    500: '#06B6D4',
                },
                green: {
                    400: '#4ADE80',
                    500: '#22C55E',
                },
                yellow: {
                    400: '#FACC15',
                    500: '#EAB308',
                },
                red: {
                    400: '#F87171',
                    500: '#EF4444',
                },
                text: {
                    primary: '#F1F0FF',
                    secondary: '#A09DC0',
                    muted: '#6B6890',
                },
            },
            fontFamily: {
                sans: ['Inter', 'system-ui', 'sans-serif'],
                mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
            },
            backgroundImage: {
                'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
                'purple-glow': 'radial-gradient(ellipse at top, #7C3AED20 0%, transparent 60%)',
            },
            boxShadow: {
                'card': '0 4px 24px rgba(0, 0, 0, 0.4)',
                'elevated': '0 8px 32px rgba(0, 0, 0, 0.5)',
                'purple': '0 0 20px rgba(124, 58, 237, 0.3)',
                'purple-lg': '0 0 40px rgba(124, 58, 237, 0.4)',
            },
            borderRadius: {
                xl: '0.75rem',
                '2xl': '1rem',
                '3xl': '1.5rem',
            },
        },
    },
    plugins: [],
}

module.exports = config
