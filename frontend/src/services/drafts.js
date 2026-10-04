// Preserve File objects and upload identities so retrying a pipeline does not re-upload CVs.
async function openDatabase() {
  return new Promise((resolve, reject) => { const request = indexedDB.open('recruit-studio-react-drafts', 1); request.onupgradeneeded = () => request.result.createObjectStore('jobs', { keyPath: 'id' }); request.onsuccess = () => resolve(request.result); request.onerror = () => reject(request.error); });
}
export async function readDrafts(id) {
  const db = await openDatabase();
  try { return await new Promise((resolve, reject) => { const request = db.transaction('jobs').objectStore('jobs').get(id); request.onsuccess = () => resolve(request.result?.entries || []); request.onerror = () => reject(request.error); }); } finally { db.close(); }
}
export async function writeDrafts(id, entries) {
  const db = await openDatabase();
  try { await new Promise((resolve, reject) => { const tx = db.transaction('jobs', 'readwrite'); tx.objectStore('jobs').put({ id, entries }); tx.oncomplete = resolve; tx.onerror = () => reject(tx.error); }); } finally { db.close(); }
}
export function screeningKey(job, applicationId, options = {}) {
  const slot = `recruit-react-run:${applicationId}`;
  const signature = JSON.stringify([job.id, job.updated_at, job.body, job.weights, options]);
  let stored; try { stored = JSON.parse(sessionStorage.getItem(slot)); } catch { /* Ignore malformed cache. */ }
  if (!stored || stored.signature !== signature) { stored = { signature, key: crypto.randomUUID() }; sessionStorage.setItem(slot, JSON.stringify(stored)); }
  return stored.key;
}
export const clearScreeningKey = applicationId => sessionStorage.removeItem(`recruit-react-run:${applicationId}`);
