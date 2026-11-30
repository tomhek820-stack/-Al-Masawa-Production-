'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const window={__INPUT__:{theme:{colors:{}},timing:[],lines:[]}};
vm.runInNewContext(fs.readFileSync('vendor/motion_studio/runtime/core.js','utf8'),{window});
const transition=window.ENG.util.sceneTransition;
for(const style of ['wipe-left','wipe-right','wipe-up','wipe-down']){
 const start=transition(0,style),mid=transition(.5,style),end=transition(1,style);
 assert.ok(start.includes('100.00%'),style+' must begin fully masked');
 assert.ok(mid.includes('%')&&!mid.includes('100.00%'),style+' must reveal progressively');
 assert.equal(end,'inset(0)',style+' must finish fully revealed');
}
assert.equal(transition(-1,'wipe-left'),transition(0,'wipe-left'),'progress must clamp at zero');
assert.equal(transition(2,'wipe-right'),'inset(0)','progress must clamp at one');
assert.equal(transition(.5,'unknown'),transition(.5,'wipe-left'),'unknown style must use safe default');
console.log('cinematic scene transition tests passed');

// Production-render gate: verify these masks before publishing the preview artifact.
