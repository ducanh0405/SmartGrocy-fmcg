/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./src/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: {
    extend: {
      colors: {
        primary: { 50: '#E3F2FD', 100: '#BBDEFB', 500: '#1976D2', 600: '#1565C0', 900: '#0D47A1' },
      },
    },
  },
  plugins: [],
};
