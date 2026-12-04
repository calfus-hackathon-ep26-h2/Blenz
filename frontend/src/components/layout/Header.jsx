import ProfileMenu from './ProfileMenu';

/** Full-width top bar. The brand block is as wide as the sidebar so the two line up. */
export default function Header() {
  return (
    <header className="lg-header flex items-stretch">
      <div className="lg-header-brand flex items-center gap-2 px-4">
        <div className="lg-logo-mark">L</div>
        <span className="fw-bold fs-5">LegisGenie</span>
      </div>

      <div className="flex-1 flex items-center justify-end gap-4 px-4 px-xl-5">
        <a href="#news" className="text-muted text-decoration-none"><i className="bi bi-megaphone me-1" />News</a>
        <a href="#support" className="text-muted text-decoration-none"><i className="bi bi-question-circle me-1" />Support</a>
        <ProfileMenu />
      </div>
    </header>
  );
}
