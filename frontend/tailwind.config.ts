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
        palm: {
          950: "#0D241C",
          900: "#14352A",
          800: "#1C4A3A",
          700: "#245F4B",
          600: "#2E765E",
          500: "#3D9175",
          100: "#E4F0EB",
          50: "#F2F8F5",
        },
        sand: {
          950: "#3D2B1A",
          900: "#5C4028",
          700: "#8A6340",
          500: "#B88A5A",
          300: "#DFC4A2",
          200: "#EDDDC7",
          100: "#F6EFE4",
          50: "#FBF8F3",
        },
        bronze: {
          700: "#7C5629",
          600: "#9A6B35",
          500: "#B48349",
          400: "#CCA06B",
          100: "#F4E9D8",
        },
        charcoal: {
          950: "#0E1111",
          900: "#151A19",
          850: "#1B2220",
          800: "#232C29",
          700: "#323E3A",
          600: "#4A5A54",
          400: "#82948D",
          300: "#A8B7B1",
        },
      },
      fontFamily: {
        display: ["var(--font-display)", "Georgia", "serif"],
        sans: ["var(--font-sans)", "var(--font-arabic)", "system-ui", "sans-serif"],
        arabic: ["var(--font-arabic)", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
