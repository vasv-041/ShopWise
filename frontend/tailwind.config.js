/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          beige:      '#E9E0D2',
          ivory:      '#F6F2EA',
          forest:     '#71886A',
          forestDark: '#566950',
          charcoal:   '#383A38',
          muted:      '#8C8982',
          brick:      '#B8574B',
          slate:      '#64889A',
          stone:      '#D6D3CC',
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'Inter', 'sans-serif'],
      },
      borderRadius: {
        '2xl': '1rem',
        '3xl': '1.5rem',
      },
    },
  },
  plugins: [],
}
