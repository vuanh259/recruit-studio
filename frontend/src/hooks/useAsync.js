import { useState } from 'react';

export function useAsync() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function run(task) {
    setBusy(true); setError('');
    try { return await task(); } catch (err) { setError(err.message || 'Không thể hoàn tất thao tác.'); return undefined; } finally { setBusy(false); }
  }
  return { busy, error, setError, run };
}
