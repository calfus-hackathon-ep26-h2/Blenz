const parseDemoUsers = () => {
  try {
    const users = JSON.parse(import.meta.env.VITE_DEMO_USERS ?? '[]');
    return Array.isArray(users) ? users : [];
  } catch {
    console.error('VITE_DEMO_USERS in .env is not valid JSON.');
    return [];
  }
};

// Passwords are never kept in the bundle: sign-in is checked by the backend.
export const DEMO_USERS = parseDemoUsers().map(({ password, ...user }) => user);
