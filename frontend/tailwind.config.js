/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#111827",
        panel: "#f7f8fa",
        line: "#d9dde5",
        buy: "#127c4a",
        caution: "#a15c00",
        danger: "#b42318"
      },
      boxShadow: {
        grid: "0 1px 0 rgba(17, 24, 39, 0.08)"
      }
    }
  },
  plugins: []
};
