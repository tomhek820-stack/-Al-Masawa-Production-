'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const window = { __INPUT__: { theme: { colors: {} }, lines: [], timing: [] } };
vm.runInNewContext(fs.readFileSync('vendor/motion_studio/runtime/core.js', 'utf8'), { window });
const ENG = window.ENG;
const p0 = ENG.util.flowPoint([-100, 20], [100, 60], 0);
const pHalf = ENG.util.flowPoint([-100, 20], [100, 60], 0.5);
const p1 = ENG.util.flowPoint([-100, 20], [100, 60], 1);
assert.equal(p0.x, -100); assert.equal(p0.y, 20);
assert.equal(pHalf.x, 0); assert.equal(pHalf.y, 40);
assert.equal(p1.x, 100); assert.equal(p1.y, 60);
assert.equal(ENG.util.flowPoint([0, 0], [10, 10], 2).x, 10);

vm.runInNewContext(fs.readFileSync('vendor/motion_studio/runtime/macros.js', 'utf8'), { ENG });
const scene = ENG.macros['network-flow']({});
assert.equal(scene.filter(x => x.type === 'flow').length, 3);
assert.equal(scene.filter(x => x.type === 'card').length, 4);
const custom = ENG.macros['network-flow']({ items: [
  { text: 'هاتف', icon: 'smartphone' },
  { text: 'بوابة API', icon: 'server' },
  { text: 'تطبيق', icon: 'app-window' },
] });
assert.equal(custom.filter(x => x.type === 'flow').length, 2);
assert.equal(custom.filter(x => x.type === 'card').length, 3);

const elements = fs.readFileSync('vendor/motion_studio/runtime/elements.js', 'utf8');
assert.match(elements, /els\\.flow=\\{build\\(s,p,sc\\)/);
assert.match(elements, /ENG\\.util\\.flowPoint\\(from,to,k\\)/);
console.log('deterministic data-flow tests passed');
