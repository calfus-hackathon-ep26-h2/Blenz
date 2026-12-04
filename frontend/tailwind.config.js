// Colours come from CSS variables in src/styles/theme.css – never hard-code colours here.
const withVar = (name) => ({ opacityValue }) =>
  `rgba(var(${name}), ${opacityValue ?? 1})`;

/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  // Bootstrap already ships a reset, so Tailwind's is turned off.
  corePlugins: { preflight: false },
  theme: {
    extend: {
      colors: {
        primary: withVar('--primary-rgb'),
        secondary: withVar('--secondary-rgb'),
        accent: withVar('--accent-rgb'),
        surface: 'var(--surface)',
        page: 'var(--bg)',
        line: 'var(--border)',
        ink: 'var(--text)',
        muted: 'var(--muted)',
      },
    },
  },
};
