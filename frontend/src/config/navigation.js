// Sidebar is generated from this file. `roles` (optional) limits who sees the link.
export const NAV_SECTIONS = [
  {
    items: [
      { label: 'Dashboard', path: '/dashboard', icon: 'bi-grid' },
      { label: 'Projects', path: '/projects', icon: 'bi-folder2' },
      { label: 'Reports', path: '/reports', icon: 'bi-file-earmark-text' },
      { label: 'Evidences', path: '/evidences', icon: 'bi-archive' },
    ],
  },
  {
    bottom: true, // pinned to the bottom of the sidebar
    items: [{ label: 'Settings', path: '/settings', icon: 'bi-gear', roles: ['admin'] }],
  },
];
