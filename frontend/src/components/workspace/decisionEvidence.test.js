import test from 'node:test';
import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

test('HM brief renders JD, actual CV quotes, interview observations and uncertainty without inferring a verdict', async () => {
  const output = await build({
    stdin: { contents: `import React from 'react'; import { renderToStaticMarkup } from 'react-dom/server';
      import Brief from './ManagerEvidenceBrief.jsx';
      export const html = renderToStaticMarkup(<Brief info={{ screening_stale: true, criteria: [{key:'skills',label:'API requirement', evidence:[{quote:'Built API in a project'}],recruiter_review:'accepted',review_note:'HR checked'}] }} interviews={[{id:'q',criterion:'API',question:'Explain a test',score:5,notes:'Legacy note'}]} />);`,
      resolveDir: fileURLToPath(new URL('.', import.meta.url)), loader: 'jsx' },
    bundle: true, write: false, platform: 'node', format: 'cjs', jsx: 'automatic', loader: { '.css': 'empty' },
  });
  const module = { exports: {} };
  new Function('require', 'module', 'exports', output.outputFiles[0].text)(createRequire(import.meta.url), module, module.exports);
  const { html } = module.exports;
  for (const text of ['API requirement', 'Built API in a project', 'HR checked', 'Explain a test', 'Legacy note', 'Chưa lưu câu trả lời', 'Điểm CV đang cũ']) assert.ok(html.includes(text), text);
  assert.ok(!html.includes('Ứng viên chắc chắn phù hợp'));
});
