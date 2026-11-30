'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const window = { __INPUT__: { theme: { colors: {} }, timing: [], lines: [] } };
vm.runInNewContext(fs.readFileSync('vendor/motion_studio/runtime/core.js', 'utf8'), { window });
const particle = window.ENG.util.depthParticle;
for (let layer = 0; layer < 3; layer++) {
  for (let index = 0; index < 18; index++) {
    const a = particle(index, 12.5, 1080, 1920, layer);
    const b = particle(index, 12.5, 1080, 1920, layer);
    assert.deepEqual(JSON.parse(JSON.stringify(a)), JSON.parse(JSON.stringify(b)), 'particle layout must be deterministic');
    assert.ok(Number.isFinite(a.x) && Number.isFinite(a.y) && Number.isFinite(a.radius) && Number.isFinite(a.alpha));
    assert.ok(a.x > -24 && a.x < 1104, 'horizontal drift must remain bounded');
    assert.ok(a.y >= -12 && a.y <= 1932, 'vertical wrap must remain bounded');
    assert.ok(a.radius > 0 && a.alpha >= 0 && a.alpha <= 1);
    assert.equal(a.layer, layer);
  }
}
assert.ok(particle(4, 10, 1080, 1920, 0).radius < particle(4, 10, 1080, 1920, 2).radius);
assert.notDeepEqual(particle(4, 10, 1080, 1920, 0), particle(4, 10, 1080, 1920, 2));
console.log('cinematic depth particle tests passed');
