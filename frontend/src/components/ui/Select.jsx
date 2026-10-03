import { useEffect, useId, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Check, ChevronDown } from 'lucide-react';

export default function Select({ value, onChange, options, ariaLabel, disabled = false, className = '' }) {
  const id = useId();
  const triggerRef = useRef(null);
  const menuRef = useRef(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [position, setPosition] = useState(null);
  const isMatch = (optVal, val) => optVal === val || String(optVal) === String(val ?? '');
  const selectedIndex = Math.max(0, options.findIndex(option => isMatch(option.value, value)));
  const selected = options[selectedIndex];

  function openMenu() {
    if (disabled || !options.length) return;
    const rect = triggerRef.current.getBoundingClientRect();
    const height = Math.min(272, options.length * 38 + 12);
    const up = window.innerHeight - rect.bottom < height + 12 && rect.top > height + 12;
    setPosition({ top: up ? rect.top - height - 6 : rect.bottom + 6, left: rect.left, width: Math.max(rect.width, 170) });
    setActive(selectedIndex);
    setOpen(true);
  }

  useEffect(() => {
    if (!open) return;
    function closeOutside(event) {
      if (!triggerRef.current?.contains(event.target) && !menuRef.current?.contains(event.target)) setOpen(false);
    }
    function closeOnEscape(event) { if (event.key === 'Escape') { event.stopPropagation(); setOpen(false); triggerRef.current?.focus(); } }
    function closeOnOutsideScroll(event) {
      if (event.target instanceof Node && menuRef.current?.contains(event.target)) return;
      setOpen(false);
    }
    function closeOnResize() { setOpen(false); }
    document.addEventListener('pointerdown', closeOutside);
    document.addEventListener('keydown', closeOnEscape, true);
    window.addEventListener('resize', closeOnResize);
    window.addEventListener('scroll', closeOnOutsideScroll, true);
    return () => { document.removeEventListener('pointerdown', closeOutside); document.removeEventListener('keydown', closeOnEscape, true); window.removeEventListener('resize', closeOnResize); window.removeEventListener('scroll', closeOnOutsideScroll, true); };
  }, [open]);

  function choose(option) { if (option.disabled) return; onChange(option.value); setOpen(false); triggerRef.current?.focus(); }
  function keyDown(event) {
    if (disabled) return;
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      if (!open) openMenu();
      else setActive(index => (index + (event.key === 'ArrowDown' ? 1 : -1) + options.length) % options.length);
    } else if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault(); if (open) choose(options[active]); else openMenu();
    } else if (event.key === 'Home' && open) { event.preventDefault(); setActive(0); }
    else if (event.key === 'End' && open) { event.preventDefault(); setActive(options.length - 1); }
  }

  const menu = open && position && <div id={id} ref={menuRef} role="listbox" aria-label={ariaLabel} className="theme-select-menu" style={position}>
    {options.map((option, index) => <button key={option.value} type="button" role="option" aria-selected={isMatch(option.value, value)} disabled={option.disabled} className={`${index === active ? 'is-active' : ''} ${isMatch(option.value, value) ? 'is-selected' : ''}`} onMouseEnter={() => setActive(index)} onClick={() => choose(option)}>
      <span>{option.label}</span>{isMatch(option.value, value) && <Check size={15} />}
    </button>)}
  </div>;

  return <span className={`theme-select ${className}`}>
    <button ref={triggerRef} type="button" className="theme-select-trigger" aria-label={ariaLabel} aria-haspopup="listbox" aria-controls={open ? id : undefined} aria-expanded={open} disabled={disabled} onClick={() => open ? setOpen(false) : openMenu()} onKeyDown={keyDown}>
      <span>{selected?.label || 'Chọn một mục'}</span><ChevronDown size={15} className={open ? 'rotated' : ''} />
    </button>
    {menu && createPortal(menu, triggerRef.current?.closest('dialog') || document.body)}
  </span>;
}
