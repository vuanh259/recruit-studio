import { useEffect, useRef } from 'react';
import { X } from 'lucide-react';

export default function Modal({ title, children, footer, onClose, wide = false, comparison = false, className = '' }) {
  const ref = useRef(null);
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  useEffect(() => { const dialog = ref.current; dialog.showModal(); const handleCancel = event => { event.preventDefault(); closeRef.current(); }; dialog.addEventListener('cancel', handleCancel); return () => { dialog.removeEventListener('cancel', handleCancel); dialog.close(); }; }, []);
  return <dialog ref={ref} className={`modal ${wide ? 'wide' : ''} ${comparison ? 'comparison' : ''} ${className}`} onClick={event => { if (event.target === ref.current) { const rect = ref.current.getBoundingClientRect(); if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) onClose(); } }}><header className="modal-header"><h2>{title}</h2><button className="icon-button" onClick={onClose} aria-label="Đóng cửa sổ"><X size={20} /></button></header><div className="modal-body">{children}</div>{footer && <footer className="modal-footer">{footer}</footer>}</dialog>;
}
