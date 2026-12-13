/**
 * Dance Inline Alicante — Paleta Stone + Terracota Mediterránea
 */

/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./templates/**/*.html",
    "./accounts/**/*.html",
    "./core/**/*.html",
    "./quedadas/**/*.html",
    "./encuestas/**/*.html",
    "./encuestas/**/*.py",
    "./static/js/**/*.js",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#FFF7ED",
          100: "#FFEDD5",
          200: "#FED7AA",
          300: "#FDBA74",
          400: "#FB923C",
          500: "#EA580C",
          600: "#C2410C",
          700: "#9A3412",
          800: "#7C2D12",
          900: "#431407",
        },
      },
      fontFamily: {
        display: ['"Plus Jakarta Sans"', "system-ui", "-apple-system", "sans-serif"],
        body: ['"Plus Jakarta Sans"', "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
