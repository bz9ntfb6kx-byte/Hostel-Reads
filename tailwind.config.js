/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./nivaas/templates/**/*.html", "./nivaas/**/*.py", "./data/**/*.json"],
  theme: {
    extend: {
      colors: {
        cream: "#F9F7F2",
        forest: {
          DEFAULT: "#2D4A3E",
          dark: "#243C32",
          muted: "#3D5C4F",
        },
        tan: {
          DEFAULT: "#C4A574",
          soft: "#E8E0D0",
          label: "#B0894F",
        },
        sage: "#EDE8DC",
        peach: "#F3D5C2",
        mint: "#D5E8D4",
      },
      fontFamily: {
        serif: ["Fraunces", "Georgia", "serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      borderRadius: {
        "4xl": "2rem",
      },
      boxShadow: {
        card: "0 10px 40px -20px rgba(45, 74, 62, 0.25)",
      },
    },
  },
  plugins: [],
};
