// Basic regression checks that run under `npm test` on a supported install.
import {describe,it,expect} from 'vitest';
import en from './locales/en.json';
import mr from './locales/mr.json';
import hi from './locales/hi.json';
import fs from 'node:fs';

const pages=fs.readFileSync(new URL('./pages/Pages.jsx',import.meta.url),'utf8');
const app=fs.readFileSync(new URL('./App.jsx',import.meta.url),'utf8');
describe('Farmer UI regression checks',()=>{
 it('all 3 languages contain the same UI keys',()=>{
  expect(Object.keys(mr).sort()).toEqual(Object.keys(en).sort());
  expect(Object.keys(hi).sort()).toEqual(Object.keys(en).sort());
 });
 it('model probabilities and model names are not exposed in prediction cards',()=>{
  const card=pages.split('export function PredictPage(')[1].split('export function Analysis(')[0];
  expect(card).not.toContain('result.confidence');
  expect(card).not.toContain('result.model');
 });
 it('prediction result is cleared when input changes',()=>{
  expect(pages).toContain('setResult(null)');
 });
 it('report supports fallback browser printing',()=>{
  expect(pages).toContain("t('pdfFallback')");
  expect(pages).toContain('id="report-print-preview"');
 });
 it('does not mount AI chat while retaining prediction routes',()=>{
  expect(app).not.toContain('<Chat');
  expect(app).toContain('path="/crop"');
  expect(app).toContain('path="/fertilizer"');
  expect(app).toContain('path="/yield"');
 });
});
