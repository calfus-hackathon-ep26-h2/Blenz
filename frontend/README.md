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
| `npm test` | Run all tests once |
| `npm run test:watch` | Re-run tests as you edit |

## Tests

Tests live in `tests/` and mirror `src/`. They use Vitest and React Testing Library.
They use their own fake users (set in `vite.config.js`), so they do not need your `.env`.

### Run the tests

```bash
cd frontend
npm install          # first time only
npm test
```

A passing run ends with:

```
Test Files  12 passed (12)
     Tests  48 passed (48)
```

### Useful variations

| Goal | Command |
|---|---|
| Re-run automatically while you edit | `npm run test:watch` |
| Run one file | `npx vitest run tests/config/roles.test.js` |
| Run tests whose name contains a word | `npx vitest run -t "auditor"` |
| Show every test name | `npx vitest run --reporter=verbose` |

### Check that the tests really work

A test that can never fail proves nothing. To confirm they catch bugs:

1. Break something on purpose. In `src/config/roles.js`, change the auditor line to `can: ['run_scan']`.
2. Run `npm test`. Two tests should fail: "keeps the auditor read-only" and "hides the Scan button from auditors".
3. Undo the change and run `npm test` again. Everything should pass.

### Add a test

1. Create `tests/<area>/<Name>.test.jsx`, matching the path of the file in `src/`.
2. For pages and components that use routing or login, use the helpers in `tests/utils/renderWithProviders.jsx`:
   - `loginAs('admin' | 'manager' | 'auditor')` pretends that user is logged in.
   - `renderWithProviders(<Page />, { route: '/projects' })` renders with the router and auth set up.
3. Run `npm test`.

### What is covered

Roles and permissions, demo-user loading, the api layer, route protection, the login flow, sidebar visibility by role, project tiles and search, the project page, and the scan confirmation.
Not covered yet: Dashboard, Reports, Evidences and Settings pages, and the header profile menu.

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
│   ├── layout/    Sidebar (modules and their sections), Header, ProfileMenu
│   └── common/    ProjectCard, StatCard, DataTable, EmptyState, Modal, Tabs ...
├── pages/         Dashboard, Projects, ProjectDetail, Reports, Evidences,
│                  Connectors, Billing, Settings, auth/Login
├── config/        modules.js (modules, sections, paths), navigation.js, roles.js
├── context/       AuthContext (login session)
├── services/      api.js (all data access; module-scoped functions)
├── data/mock/     mock data; modules.js maps each module to its data
├── hooks/         useFetch, useModuleId
└── routes/        AppRoutes, ModuleRoute, ProtectedRoute
tests/             test cases, same layout as src/
```

## Modules and routes

Every module (HR, Admin, IT, Labour, Compliance) has the same six sections:
Dashboard, Projects, Reports, Evidences, Connectors and Billing (admin only).

- URLs: `/m/<module>/<section>`, for example `/m/it/projects` or `/m/hr/billing`.
- The sidebar lists the modules. The open module expands to show its sections.
- Only IT has mock data. The other modules show empty states, so their layout is complete.
- Old links such as `/dashboard` and `/projects` redirect to the IT module.

## Common changes

**Change the theme colours:** edit the three RGB variables at the top of `src/styles/theme.css`. Tailwind and Bootstrap both follow. Indigo and Slate presets are listed in that file.

**Add a module:** add an entry to `MODULES` in `src/config/modules.js`, and add its data to `src/data/mock/modules.js` if it has mock data.

**Add a section to every module:** add an entry to `MODULE_SECTIONS` in `src/config/modules.js`, add a page, and register the route under `/m/:moduleId` in `src/routes/AppRoutes.jsx`.

**Restrict a link to some roles:** add `roles: ['admin']` to the item in `MODULE_SECTIONS` or `SETTINGS_LINK`.

**Connect the backend:** every page gets its data through `src/services/api.js`. Replace each function's mock return with a `fetch()` call. Pages do not change.
