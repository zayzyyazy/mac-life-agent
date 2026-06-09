/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
      colors: {
        void: '#07080f',
        surface: 'rgba(18, 20, 32, 0.72)',
        edge: 'rgba(255, 255, 255, 0.08)',
        muted: '#94a3b8',
      },
      boxShadow: {
        glow: '0 0 40px rgba(139, 92, 246, 0.25)',
        'glow-sm': '0 0 20px rgba(139, 92, 246, 0.15)',
      },
    },
  },
  plugins: [],
};
