import type { Config } from 'tailwindcss'

const config: Config = {
  content: [
    './app/**/*.{ts,tsx}',
    './components/**/*.{ts,tsx}',
    './lib/**/*.{ts,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        bg: {
          primary: '#f4f4f6',
          secondary: '#ffffff',
          card: '#ffffff',
          elevated: '#ededf0',
        },
        border: {
          subtle: '#eaeaee',
          DEFAULT: '#dddde5',
          strong: '#c4c4cc',
        },
        txt: {
          primary: '#0a0a0c',
          secondary: '#4a4a55',
          muted: '#9a9aaa',
        },
        gold: {
          DEFAULT: '#b45309',
          light: '#d97706',
          dark: '#92400e',
          dim: '#fffbeb',
        },
        status: {
          'pre-prod': '#f97316',
          broadcast: '#0ea5e9',
          'post-prod': '#818cf8',
          review: '#f59e0b',
          draft: '#6b7280',
          rendering: '#f97316',
          complete: '#22c55e',
          overdue: '#ef4444',
          live: '#22c55e',
        },
      },
      fontFamily: {
        sans: ['var(--font-inter)', 'Noto Sans Telugu', 'sans-serif'],
        telugu: ['Noto Sans Telugu', 'sans-serif'],
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-in-out',
        'slide-in': 'slideIn 0.2s ease-out',
        pulse: 'pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(4px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideIn: {
          '0%': { opacity: '0', transform: 'translateX(-8px)' },
          '100%': { opacity: '1', transform: 'translateX(0)' },
        },
      },
    },
  },
  plugins: [],
}

export default config
