/** Bootstrap-styled modal controlled by React state. */
export default function Modal({ open, title, onClose, children, footer, size }) {
  if (!open) return null;
  return (
    <>
      <div className="modal d-block" tabIndex={-1} onClick={onClose}>
        <div className={`modal-dialog modal-dialog-centered${size ? ` modal-${size}` : ''}`} onClick={(e) => e.stopPropagation()}>
          <div className="modal-content" style={{ borderRadius: 14 }}>
            <div className="modal-header">
              <h5 className="modal-title">{title}</h5>
              <button type="button" className="btn-close" onClick={onClose} aria-label="Close" />
            </div>
            <div className="modal-body">{children}</div>
            {footer && <div className="modal-footer">{footer}</div>}
          </div>
        </div>
      </div>
      <div className="modal-backdrop show" />
    </>
  );
}
