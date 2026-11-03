/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./templates/**/*.html", "./static/js/**/*.js"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
    },
  },
  plugins: [require("daisyui")],
  daisyui: {
    themes: [
      {
        manifesta: {
          primary: "#0f766e",
          "primary-content": "#ecfeff",
          secondary: "#1d4ed8",
          "secondary-content": "#eff6ff",
          accent: "#b45309",
          "accent-content": "#fffbeb",
          neutral: "#1f2937",
          "neutral-content": "#f9fafb",
          "base-100": "#f8fafc",
          "base-200": "#eef2f7",
          "base-300": "#dbe3ee",
          "base-content": "#172033",
          info: "#0e7490",
          success: "#15803d",
          warning: "#b45309",
          error: "#b91c1c",
        },
        manifestaDark: {
          primary: "#2dd4bf",
          "primary-content": "#042f2e",
          secondary: "#60a5fa",
          "secondary-content": "#172554",
          accent: "#fbbf24",
          "accent-content": "#451a03",
          neutral: "#0f172a",
          "neutral-content": "#e2e8f0",
          "base-100": "#0b1220",
          "base-200": "#111a2b",
          "base-300": "#1c2a42",
          "base-content": "#e5edf8",
          info: "#22d3ee",
          success: "#4ade80",
          warning: "#fbbf24",
          error: "#f87171",
        },
      },
    ],
  },
};
