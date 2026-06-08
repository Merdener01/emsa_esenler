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
        brand: {
          primary: "#4F46E5",
          light:   "#EEF2FF",
          dark:    "#3730A3",
          amber:   "#F59E0B",
          amber2:  "#FEF3C7",
          teal:    "#0D9488",
          teal2:   "#CCFBF1",
          rose:    "#E11D48",
          rose2:   "#FFE4E6",
          green:   "#16A34A",
          green2:  "#DCFCE7",
          purple:  "#7C3AED",
          purple2: "#F5F3FF",
        },
        warm: {
          50:  "#FFFBF5",
          100: "#FFF7ED",
          200: "#FED7AA",
          300: "#FDBA74",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      borderRadius: {
        "4xl": "2rem",
        "5xl": "2.5rem",
      },
      boxShadow: {
        card:  "0 1px 3px 0 rgb(0 0 0 / 0.05), 0 1px 2px -1px rgb(0 0 0 / 0.05)",
        lift:  "0 4px 16px 0 rgb(79 70 229 / 0.12)",
        amber: "0 4px 16px 0 rgb(245 158 11 / 0.20)",
        green: "0 4px 16px 0 rgb(22 163 74 / 0.20)",
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "bounce-in":  "bounceIn 0.4s ease-out",
        "fade-up":    "fadeUp 0.3s ease-out",
      },
      keyframes: {
        bounceIn: {
          "0%":   { transform: "scale(0.8)", opacity: "0" },
          "70%":  { transform: "scale(1.05)" },
          "100%": { transform: "scale(1)",   opacity: "1" },
        },
        fadeUp: {
          "0%":   { transform: "translateY(8px)", opacity: "0" },
          "100%": { transform: "translateY(0)",   opacity: "1" },
        },
      },
    },
  },
  plugins: [],
};
export default config;
