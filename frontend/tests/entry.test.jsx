import { expect, it, vi } from 'vitest';

const root = vi.hoisted(() => ({ render: vi.fn(), element: null }));
vi.mock('react-dom/client', () => ({ createRoot: vi.fn(element => { root.element = element; return { render: root.render }; }) }));

it('entry mounts the application into the designated root, not an unrelated element', async () => {
  const element = document.createElement('div'); element.id = 'root'; document.body.append(element);
  await import('../src/main.jsx');
  expect(root.element).toBe(element); expect(root.render).toHaveBeenCalledOnce();
  expect(root.render.mock.calls[0][0].type.toString()).toContain('react.strict_mode');
  element.remove();
});
