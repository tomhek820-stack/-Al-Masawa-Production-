'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const ENG = { macros: {}, IN: { dir: 'rtl' } };
vm.runInNewContext(fs.readFileSync('vendor/motion_studio/runtime/macros.js', 'utf8'), { ENG });
const elements = ENG.macros.compare({
  bad: { text: 'خطأ بلا معالجة', icon: 'x' },
  good: { text: 'تعلم من النتيجة', icon: 'check' },
});
const rejection = elements.find(item => item.type === 'stamp' && item.kind === 'x');
const approval = elements.find(item => item.type === 'stamp' && item.kind === 'check');
const badCard = elements.find(item => item.type === 'card');
assert.equal(rejection.size, 150, 'rejection stamp should stay compact');
assert.equal(rejection.y, -260, 'rejection stamp should align with the icon zone');
assert.equal(approval.size, 90, 'approval stamp should not compete with the label');
assert.equal(approval.y, 140, 'approval stamp should sit above the good-card label');
assert.equal(badCard.children.find(item => item.type === 'text').y, 80);
console.log('compare macro layout tests passed');

const data = ENG.macros.data({});
const disclaimer = data.find(
  item => item.type === 'text' && item.text === 'قيم توضيحية وليست نتائج فعلية'
);
assert.ok(disclaimer, 'data macro must disclose that sample metrics are illustrative');
assert.equal(disclaimer.size, 36, 'illustrative-data disclaimer must be readable on mobile');
assert.equal(disclaimer.color, 'tx', 'disclaimer must use high-contrast text color');
assert.equal(disclaimer.y, 465);
assert.equal(disclaimer.w, 940);
console.log('data macro disclaimer tests passed');
