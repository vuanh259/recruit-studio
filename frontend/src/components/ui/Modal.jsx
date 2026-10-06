import { useEffect, useRef, useState } from 'react';
import { Maximize2, Minimize2, X } from 'lucide-react';

export default function Modal({ title, children, footer, onClose, wide = false, comparison = false, className = '', allowMaximize = false }) {
  const ref = useRef(null);
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  const [isMaximized, setIsMaximized] = useState(false);

  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    const handleCancel = event => { event.preventDefault(); closeRef.current(); };
    dialog.addEventListener('cancel', handleCancel);
    return () => { dialog.removeEventListener('cancel', handleCancel); dialog.close(); };
  }, []);

  const canMaximize = allowMaximize || comparison;

  return (
    <dialog
      ref={ref}
      className={`modal ${wide ? 'wide' : ''} ${comparison ? 'comparison' : ''} ${isMaximized ? 'is-maximized' : ''} ${className}`}
      onClick={event => {
        if (event.target === ref.current) {
          const rect = ref.current.getBoundingClientRect();
          if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) onClose();
        }
      }}
    >
      <header className="modal-header">
        <h2>{title}</h2>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {canMaximize && (
            <button
              type="button"
              className="icon-button"
              onClick={() => setIsMaximized(v => !v)}
              title={isMaximized ? 'Thu nhỏ về kích thước chuẩn' : 'Phóng to toàn màn hình'}
              aria-label={isMaximized ? 'Thu nhỏ cửa sổ' : 'Phóng to toàn màn hình'}
            >
              {isMaximized ? <Minimize2 size={18} /> : <Maximize2 size={18} />}
            </button>
          )}
          <button className="icon-button" onClick={onClose} aria-label="Đóng cửa sổ">
            <X size={20} />
          </button>
        </div>
      </header>
      <div className="modal-body">{children}</div>
      {footer && <footer className="modal-footer">{footer}</footer>}
    </dialog>
  );
}
