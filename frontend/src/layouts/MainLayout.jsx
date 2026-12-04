import { Outlet } from 'react-router-dom';
import Sidebar from '../components/layout/Sidebar';
import Header from '../components/layout/Header';

/** Shell for every authenticated page: full-width header on top, sidebar + content below. */
export default function MainLayout() {
  return (
    <div className="flex flex-col min-h-screen">
      <Header />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 min-w-0 p-4 p-xl-5">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
