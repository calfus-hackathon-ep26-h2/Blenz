# LegisGenie Frontend

React web app for LegisGenie: dashboard, projects, reports, evidences and settings.
It runs on **mock data** for now. The backend is not connected yet.

**Stack:** React 19 · Vite · React Router · Bootstrap (components) · Tailwind (layout and spacing)

## 1. Prerequisites

- Node.js 20 or newer (`node -v`)
- npm (comes with Node)

## 2. Setup

**Install dependencies**

```bash
cd frontend
npm install
```

**Create your env file**

```bash
cp .env.example .env
```

Open `frontend/.env` and replace the placeholder with your actual user. It is one line of JSON:

```
VITE_DEMO_USERS='[{"id":1,"name":"Your Name","email":"you@example.com","password":"change-me","role":"admin","status":"Active"}]'
```

- `role` is one of `admin`, `compliance_manager` or `auditor`.
- For more users, add more `{ ... }` objects to the array, separated by commas.
- `.env` is git-ignored. Never commit it.

> `VITE_` variables are bundled into the browser build, so this is for local demos only. Real users and passwords must come from the backend.

## 3. Start

```bash
npm run dev
```

Open **http://localhost:5173** and log in with the email and password you set in `.env`.

If you change `.env`, stop the server (Ctrl+C) and run `npm run dev` again.

## Other commands

| Command | What it does |
|---|---|
| `npm run build` | Production build into `dist/` |
| `npm run preview` | Serve the production build locally |

## Troubleshooting

- **`Cannot find module .../node_modules/dist/node/cli.js`**: `node_modules` was copied from another folder and its links broke. Fix:
  ```bash
  rm -rf node_modules
  npm install
  ```
- **Port 5173 is in use**: stop the other process, or run `npm run dev -- --port 5174`.

## Project structure

```
src/
├── styles/        theme.css (colours), components.css, index.css
├── layouts/       MainLayout: header + sidebar + page, used by every page
├── components/
│   ├── layout/    Sidebar, Header, ProfileMenu, DomainSwitcher
│   └── common/    ProjectCard, StatCard, DataTable, Modal, Tabs ...
├── pages/         Dashboard, Projects, ProjectDetail, Reports, Evidences, Settings, auth/Login
├── config/        navigation.js, domains.js, roles.js
├── context/       AuthContext (login session)
├── services/      api.js (all data access)
├── data/mock/     mock data, one file per page
├── hooks/         useFetch
└── routes/        AppRoutes, ProtectedRoute
```

## Common changes

**Change the theme colours:** edit the three RGB variables at the top of `src/styles/theme.css`. Tailwind and Bootstrap both follow. Indigo and Slate presets are listed in that file.

**Add a sidebar link:** add an item in `src/config/navigation.js`. Use `roles: ['admin']` to restrict it, or `bottom: true` on a section to pin it to the bottom.

**Add a domain:** add an entry in `src/config/domains.js`. Only IT exists now.

**Connect the backend:** every page gets its data through `src/services/api.js`. Replace each function's mock return with a `fetch()` call. Pages do not change.
