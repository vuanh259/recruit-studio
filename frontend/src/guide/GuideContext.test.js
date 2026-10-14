import test from 'node:test';
import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { fileURLToPath } from 'node:url';

test('guide provider exposes the screen lifecycle used by candidate details', async () => {
  const result = await build({
    stdin: {
      contents: `
        import React from 'react';
        import { renderToString } from 'react-dom/server';
        import { MemoryRouter } from 'react-router-dom';
        import { GuideProvider, useGuide } from './GuideContext.jsx';
        let guide;
        function Detail() { guide = useGuide(); return null; }
        globalThis.document = { body: null };
        renderToString(<MemoryRouter initialEntries={['/candidates']}>
          <GuideProvider><Detail /></GuideProvider>
        </MemoryRouter>);
        export const enterScreen = guide.enterScreen;
        export const leaveScreen = guide.leaveScreen;
      `,
      resolveDir: fileURLToPath(new URL('.', import.meta.url)),
      loader: 'jsx',
    },
    bundle: true,
    write: false,
    platform: 'node',
    format: 'esm',
    jsx: 'automatic',
    plugins: [{
      name: 'guide-test-dependencies',
      setup(build) {
        build.onResolve({ filter: /AuthContext\.jsx|GuidePanel\.jsx|Highlight\.jsx|WelcomeModal\.jsx/ }, args => ({ path: args.path, namespace: 'guide-stub' }));
        build.onLoad({ filter: /.*/, namespace: 'guide-stub' }, () => ({ contents: 'export const useAuth = () => ({ user: { id: "test", role: "RECRUITER" } }); export default () => null;' }));
      },
    }],
  });
  // React's server bundle uses require for Node built-ins.
  const { createRequire } = await import('node:module');
  globalThis.require = createRequire(import.meta.url);
  try {
    const guide = await import(`data:text/javascript;base64,${Buffer.from(result.outputFiles[0].text).toString('base64')}`);
    assert.equal(typeof guide.enterScreen, 'function');
    assert.equal(typeof guide.leaveScreen, 'function');
  } finally {
    delete globalThis.document;
    delete globalThis.require;
  }
});
