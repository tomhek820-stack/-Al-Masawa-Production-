'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const window = { __INPUT__: { theme: { colors: {} }, timing: [], lines: [] } };
vm.runInNewContext(fs.readFileSync('vendor/motion_studio/runtime/core.js', 'utf8'), { window });
const cameraMotion = window.ENG.util.cameraMotion;
const start = cameraMotion(0), middle = cameraMotion(0.5), end = cameraMotion(1);
assert.equal(start.scale, 1); assert.equal(start.x, 0); assert.equal(start.y, 0);
assert.ok(middle.scale > start.scale); assert.ok(middle.y > 0);
assert.ok(end.scale > middle.scale); assert.ok(Math.abs(end.y) < 1e-9);
for (const style of ['pan-left', 'pan-right', 'pullback', 'float', 'push']) {
 const a=cameraMotion(0.25,0.025,8,style,1), b=cameraMotion(0.75,0.025,8,style,1);
 for(const frame of [a,b]){
  assert.ok(Number.isFinite(frame.x)&&Number.isFinite(frame.y)&&Number.isFinite(frame.scale));
  assert.ok(frame.scale>=0.95&&frame.scale<=1.04,style+' scale must stay subtle');
  assert.ok(Math.abs(frame.x)<=9,style+' horizontal drift must stay bounded');
  assert.ok(Math.abs(frame.y)<=9,style+' vertical drift must stay bounded');
 }
}
assert.ok(cameraMotion(0.75,0.025,8,'pan-left').x<0);
assert.ok(cameraMotion(0.75,0.025,8,'pan-right').x>0);
assert.ok(cameraMotion(0.75,0.025,8,'pullback').scale<cameraMotion(0.25,0.025,8,'pullback').scale);
console.log('cinematic camera profile tests passed');
