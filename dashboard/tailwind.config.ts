import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Cosmic Ocean Palette
        space: {
          950: "#030014", // Deepest Void
          900: "#0A0F1C", // Background
          800: "#111827", // Panel Background
        },
        neon: {
          cyan: "#00F3FF",
          purple: "#7000FF",
          pink: "#FF00E6",
        },
        glass: {
          subtle: "rgba(255, 255, 255, 0.03)",
          medium: "rgba(255, 255, 255, 0.05)",
          heavy: "rgba(255, 255, 255, 0.10)",
          border: "rgba(255, 255, 255, 0.1)",
        },
      },
      backgroundImage: {
        "gradient-radial": "radial-gradient(var(--tw-gradient-stops))",
        "cosmic-gradient": "linear-gradient(to right, #00F3FF, #7000FF)",
      },
      fontFamily: {
        sans: ["var(--font-inter)"],
        mono: ["var(--font-jetbrains-mono)"],
      },
    },
  },
  plugins: [],
};
export default config;
