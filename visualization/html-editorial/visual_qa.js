#!/usr/bin/env node

const { execFileSync } = require('node:child_process');
const { existsSync, readFileSync, writeFileSync } = require('node:fs');
const { resolve } = require('node:path');

const dirArg = process.argv.slice(2).find((arg) => arg.startsWith('--dir='));
const root = resolve(dirArg ? dirArg.slice('--dir='.length) : process.cwd());
const html = resolve(root, 'index.html');
const chrome = [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].find(existsSync);

if (!chrome || !existsSync(html)) {
  console.error('Chrome/Chromium or index.html is missing');
  process.exit(1);
}

function decodeEntities(text) {
  return text.replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>');
}

function qa(query, width, height) {
  const url = `file://${html}${query}${query.includes('?') ? '&' : '?'}qa=1`;
  const output = execFileSync(chrome, [
    '--headless=new', '--no-first-run', '--disable-gpu', '--hide-scrollbars',
    `--window-size=${width},${height}`, '--virtual-time-budget=1000', '--dump-dom', url,
  ], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
  const match = output.match(/<pre id="qa-output"[^>]*>([\s\S]*?)<\/pre>/);
  if (!match) return { error: 'qa-output not found', viewport: { width, height } };
  return JSON.parse(decodeEntities(match[1]));
}

function pngSize(file) {
  const path = resolve(root, file);
  if (!existsSync(path)) return { file, exists: false };
  const data = readFileSync(path);
  return { file, exists: true, width: data.readUInt32BE(16), height: data.readUInt32BE(20) };
}

const checks = [
  { name: 'desktop-index', result: qa('', 1600, 1200) },
  { name: 'mobile-390', result: qa('', 390, 1800) },
  { name: 'shot-1', result: qa('?shot=1', 1600, 900) },
  { name: 'shot-2', result: qa('?shot=2', 1600, 900) },
  { name: 'shot-3', result: qa('?shot=3', 1600, 900) },
];

const pngs = [1, 2, 3].map((n) => pngSize(`trend-${n}.png`));
const contact = pngSize('contact-sheet.png');
const pngs16x9 = pngs.every((p) => p.width * 9 === p.height * 16);
const domPass = checks.every(({ result }) => !result.error && !result.horizontalOverflow && result.imagesComplete);
const qaResult = { renderer: 'html-editorial', checks, pngs: [...pngs, contact], trendPngs16x9: pngs16x9, result: domPass && pngs16x9 ? 'pass' : 'review-needed' };
writeFileSync(resolve(root, 'qa.json'), `${JSON.stringify(qaResult, null, 2)}\n`);
console.log(JSON.stringify(qaResult, null, 2));
process.exitCode = qaResult.result === 'pass' ? 0 : 1;
