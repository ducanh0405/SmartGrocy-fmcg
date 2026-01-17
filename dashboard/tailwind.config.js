module.exports = {
  content: ['./src/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: {
    extend: {
      colors: {
        background: '#020617', // slate-950
        surface: '#0f172a',    // slate-900
        border: '#1e293b',     // slate-800
        primary: { 
          DEFAULT: '#3b82f6', // blue-500
          foreground: '#f8fafc' 
        },
        success: '#10b981',    // emerald-500
        warning: '#f59e0b',    // amber-500
        critical: '#ef4444',   // red-500
        text: {
          primary: '#f8fafc',  // slate-50
          muted: '#94a3b8',    // slate-400
        }
      },
      animation: {
        'glow': 'glow 2s ease-in-out infinite alternate',
      },
      keyframes: {
        glow: {
          '0%': { boxShadow: '0 0 5px rgba(59, 130, 246, 0.5)' },
          '100%': { boxShadow: '0 0 20px rgba(59, 130, 246, 0.8), 0 0 10px rgba(59, 130, 246, 0.6)' },
        }
      }
    },
  },
  plugins: [],
};
