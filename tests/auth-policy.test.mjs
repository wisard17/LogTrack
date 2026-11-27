import assert from 'node:assert/strict';
import { test } from 'node:test';
import { build } from 'esbuild';

for (const setting of [undefined, 'true', 'false', ' False ', '', 'invalid']) {
  test(`email policy with REQUIRE_UNSRAT_EMAIL=${JSON.stringify(setting)}`, async () => {
    const bundle = await build({
      entryPoints: ['src/authPolicy.ts'], bundle: true, write: false,
      format: 'esm', platform: 'node',
      define: { 'import.meta.env.REQUIRE_UNSRAT_EMAIL': setting === undefined ? 'undefined' : JSON.stringify(setting) },
    });
    const policy = await import(`data:text/javascript;base64,${Buffer.from(bundle.outputFiles[0].text).toString('base64')}`);
    const restricted = setting?.trim().toLowerCase() !== 'false';
    assert.equal(policy.requireUnsratEmail, restricted);
    for (const email of ['user@unsrat.ac.id', 'user@student.unsrat.ac.id', 'USER@UNSRAT.AC.ID']) {
      assert.equal(policy.isAllowedEmail(email), true);
    }
    for (const email of ['user@gmail.com', 'user@fakeunsrat.ac.id', 'user@unsrat.ac.id.evil.com']) {
      assert.equal(policy.isAllowedEmail(email), !restricted);
    }
    assert.equal(policy.isAllowedEmail(null), false);
    assert.equal(policy.isAllowedEmail(''), false);
  });
}
