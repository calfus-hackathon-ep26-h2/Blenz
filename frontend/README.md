# LegisGenie frontend

React + Vite, Bootstrap (components) + Tailwind (layout/spacing, preflight off).

```bash
npm install
npm run dev      # http://localhost:5173
```

## Change the theme
Edit the three RGB variables at the top of `src/styles/theme.css` – Tailwind and Bootstrap both follow.

## Test logins (mock – see src/data/mock/users.js)
| Email | Password | Role |
|---|---|---|
| admin@legisgenie.test | Admin@123 | Admin (everything + Settings) |
| manager@legisgenie.test | Manager@123 | Compliance Manager (run scans, sync) |
| auditor@legisgenie.test | Auditor@123 | Auditor (read-only) |

## Connecting the backend
All data goes through `src/services/api.js`. Replace each function's mock return with a `fetch()`; pages don't change.
Mock data lives in `src/data/mock/`.
