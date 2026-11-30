'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const window = {
  __INPUT__: {
    theme: { colors: {} },
    timing: [],
    lines: [],
  },
};
vm.runInNewContext(
  fs.readFileSync('vendor/motion_studio/runtime/core.js', 'utf8'),
  { window },
);
const cameraMotion = window.ENG.util.cameraMotion;
const start = cameraMotion(0);
const middle = cameraMotion(0.5);
const end = cameraMotion(1);

assert.equal(start.scale, 1, 'camera starts at its neutral scale');
assert.equal(start.y, 0, 'camera starts without vertical drift');
assert.ok(middle.scale > start.scale, 'camera gradually pushes in');
assert.ok(middle.y > 0, 'camera drift peaks softly during the scene');
assert.ok(end.scale > middle.scale, 'camera push remains gradual to the end');
assert.ok(Math.abs(end.y) < 1e-9, 'vertical drift settles at the end');
assert.ok(Number.isFinite(middle.scale) && Number.isFinite(middle.y));
console.log('camera motion tests passed');
