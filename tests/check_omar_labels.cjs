const assert = require('node:assert/strict');
global.window = {};
require('../omars_studies/question-highlight.js');

async function locate(lines, ref = 'Q2(b)(ii)') {
  const page = {
    getViewport: () => ({width:600, height:800, convertToViewportPoint:(x,y)=>[x,y]}),
    getTextContent: async () => ({items:lines.map((str,i)=>({
      str, transform:[1,0,0,1,50,80*(i+1)], width:6*str.length, height:12
    }))})
  };
  const canvas = {width:600,height:800,dataset:{},
    getContext:()=>new Proxy({}, {get:()=>()=>{}})};
  return window.highlightQuestion(page,canvas,ref,false);
}
(async () => {
  const parts = ['2 (a) (i) Explain','(ii) Explain','(b) (i) Compare','(ii) Compare'];
  assert.equal(await locate(parts),.4);
  assert.equal(await locate(parts,'Q2(a)(ii)'),.2);
  assert.equal(await locate(parts,'Q2(c)(ii)'),undefined);
  assert.equal(await locate(['(ii) First','(ii) Second']),undefined);
  assert.equal(await locate(['3 (b) (ii) Explain']),undefined);
  assert.equal(await locate([]),undefined);
  console.log('Label checks passed');
})();
