/* Offline checks for the React source. No test runner or native build tools required. */
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { test } = require('node:test');
const dir = path.join(__dirname, '..', 'src');
const read = rel => fs.readFileSync(path.join(dir, rel), 'utf8');
const pages = read('pages/Pages.jsx');
const app = read('App.jsx');
const locales = Object.fromEntries(['en','mr','hi'].map(code => [code,JSON.parse(read(`locales/${code}.json`))]));
test('English, Marathi and Hindi UI dictionaries match', () => {
  for (const language of ['mr','hi']) assert.deepEqual(Object.keys(locales[language]).sort(),Object.keys(locales.en).sort());
});
test('farmer-facing page no longer shows algorithm or confidence', () => {
  const predictionPage = pages.split('export function PredictPage(')[1].split('export function Analysis(')[0];
  assert.ok(!predictionPage.includes('result.confidence'));
  assert.ok(!predictionPage.includes('result.model'));
});
test('navigating between tasks clears stale results', () => {
  assert.ok(pages.includes('[kind,location.key]'));
  assert.ok(pages.includes('setResult(null)'));
});
test('report offers a working print fallback', () => {
  assert.ok(pages.includes("t('pdfFallback')"));
  assert.ok(pages.includes('id="report-print-preview"'));
  assert.ok(read('index.css').includes('#report-print-preview'));
});
test('hidden analysis page has no public router link', () => {
  assert.ok(!app.includes('path="/analysis"'));
});
try {
 const parser = require('@babel/parser');
 for(const rel of ['App.jsx','main.jsx','pages/Pages.jsx']){
  test(`${rel} contains valid JavaScript/JSX`,()=>{assert.ok(parser.parse(read(rel),{sourceType:'module',plugins:['jsx']}));});
 }
} catch (error) {
 console.warn('JSX parsing skipped: install Node dependencies to enable syntax validation.');
}

test('chatbot is removed without removing ML, history or report screens', () => {
  assert.ok(!app.includes('<Chat'));
  assert.ok(!app.includes('components/Chat'));
  assert.ok(!pages.includes('onPredicted?.'));
  for (const route of ['/crop', '/fertilizer', '/yield', '/history', '/reports'])
    assert.ok(app.includes(`path="${route}"`));
});
