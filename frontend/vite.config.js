import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Fake users for tests only – tests never read the real .env.
const TEST_USERS = [
  { id: 1, name: 'Test Admin', email: 'admin@example.test', password: 'admin-pass', role: 'admin', status: 'Active' },
  { id: 2, name: 'Test Manager', email: 'manager@example.test', password: 'manager-pass', role: 'compliance_manager', status: 'Active' },
  { id: 3, name: 'Test Auditor', email: 'auditor@example.test', password: 'auditor-pass', role: 'auditor', status: 'Active' },
];

export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
  preview: { port: 5173, allowedHosts: ['localhost', '127.0.0.1', 'host.docker.internal'] },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./tests/setup.js'],
    include: ['tests/**/*.test.{js,jsx}'],
    env: { VITE_DEMO_USERS: JSON.stringify(TEST_USERS) },
    css: false,
  },
});
