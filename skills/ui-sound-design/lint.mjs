#!/usr/bin/env node
// Web Audio UI-sound lint (T2394): reads code, never plays it.
import { readFileSync, realpathSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

// Per-type bounds from references/audio-rules.md: duration in seconds, volume as gain, Q of the filter.
export const BOUNDS = {
  click:        { duration: [0.01, 0.08], volume: [0.1, 0.6],   Q: [0.5, 10] },
  toggle:       { duration: [0.08, 0.2],  volume: [0.1, 0.4] },
  hover:        { duration: [0.03, 0.08], volume: [0.03, 0.08] },
  success:      { duration: [0.2, 0.5],   volume: [0.15, 0.5] },
  error:        { duration: [0.15, 0.4],  volume: [0.15, 0.4],  Q: [0.5, 3] },
  warning:      { duration: [0.15, 0.35], volume: [0.15, 0.4] },
  notification: { duration: [0.2, 0.8],   volume: [0.15, 0.4] },
  whoosh:       { duration: [0.1, 0.4],   volume: [0.1, 0.4],   Q: [0.5, 5] },
  pop:          { duration: [0.03, 0.08], volume: [0.15, 0.5] },
};
export const MAX_GAIN = 0.8;

const HELP = `usage: lint.mjs <file>...   (.js/.mjs whole file, .md each \`\`\`js block, .html each <script>)
Rules (exit 1 on any finding, one "file:line — [rule] message" each):
  gain-no-zero-target  exponentialRampToValueAtTime(0, ...) throws; ramp to 0.001
  volume-max-0.8       a literal gain (setValueAtTime/ramp/.value/volume default) above ${MAX_GAIN};
                       a gain node connected into an AudioParam (FM depth) is exempt
  context-singleton    more than one new AudioContext per unit, or one created in a function without a lazy guard (if (!x) / ??= / ||=)
  bounds-per-type      in play<Type>() / <type>() bodies: duration, volume and Q outside BOUNDS (literal defaults,
                       else literal gain values and "now + N" ramp ends); a value that is not a literal is not checked`;

const NUM = String.raw`(\d*\.?\d+)`;

function units(file, text) {
  const out = [];
  const push = (code, startLine) => out.push({ code, startLine });
  if (/\.m?js$/.test(file)) push(text, 1);
  else if (/\.md$/.test(file)) {
    for (const m of text.matchAll(/```(?:javascript|js)\n([\s\S]*?)```/g))
      push(m[1], text.slice(0, m.index).split('\n').length + 1);
  } else if (/\.html?$/.test(file)) {
    for (const m of text.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g))
      push(m[1], text.slice(0, m.index + m[0].indexOf('>') + 1).split('\n').length);
  }
  return out;
}

function lineOf(code, idx) { return code.slice(0, idx).split('\n').length; }

function matchClose(code, i, open, close) {
  for (let depth = 0; i < code.length; i++) {
    if (code[i] === open) depth++;
    else if (code[i] === close && --depth === 0) return i;
  }
  return code.length;
}

// Gain nodes whose output feeds an AudioParam (FM modulation depth), not the speakers.
function modGains(code) {
  return new Set([...code.matchAll(/(\w+)\.connect\(\s*[\w.]+\.(?:frequency|detune|gain|Q|playbackRate|pan)\s*\)/g)].map(m => m[1]));
}

function gainLiterals(code, mods) {
  const re = new RegExp(String.raw`(\w+)\.gain\.(?:setValueAtTime|linearRampToValueAtTime|exponentialRampToValueAtTime|setTargetAtTime)\(\s*${NUM}|(\w+)\.gain\.value\s*=\s*${NUM}`, 'g');
  return [...code.matchAll(re)].map(m => ({ node: m[1] || m[3], value: +(m[2] || m[4]), index: m.index }))
    .filter(g => !mods.has(g.node));
}

function typedBodies(code) {
  const out = [];
  const re = /(?:function\s+play([A-Z]\w*)|^\s*(?:play)?([a-z][A-Za-z_]*))\s*\(/gm;
  for (const m of code.matchAll(re)) {
    const type = (m[1] || m[2]).toLowerCase().replace(/_(on|off)$/, '');
    if (!BOUNDS[type]) continue;
    const paren = m.index + m[0].length - 1;
    const after = matchClose(code, paren, '(', ')') + 1;
    const brace = code.slice(after).search(/^\s*\{/);
    if (brace < 0) continue;
    const open = code.indexOf('{', after);
    out.push({ type, index: m.index, text: code.slice(m.index, matchClose(code, open, '{', '}') + 1) });
  }
  return out;
}

function lintUnit(code) {
  const found = [];
  const add = (idx, rule, msg) => found.push({ line: lineOf(code, idx), rule, msg });
  const mods = modGains(code);

  for (const m of code.matchAll(/exponentialRampToValueAtTime\(\s*(?:0+(?:\.0*)?|\.0+)\s*[,)]/g))
    add(m.index, 'gain-no-zero-target', 'exponentialRampToValueAtTime targets 0; use 0.001');

  for (const g of gainLiterals(code, mods))
    if (g.value > MAX_GAIN) add(g.index, 'volume-max-0.8', `gain set to ${g.value}; maximum is ${MAX_GAIN}`);
  for (const m of code.matchAll(new RegExp(String.raw`\bvolume\s*=\s*${NUM}`, 'g')))
    if (+m[1] > MAX_GAIN) add(m.index, 'volume-max-0.8', `volume default ${m[1]}; maximum is ${MAX_GAIN}`);

  const ctxs = [...code.matchAll(/new\s*\(?\s*(?:window\.)?(?:webkit)?AudioContext\b/g)];
  ctxs.forEach((m, i) => {
    const n = lineOf(code, m.index), lines = code.split('\n');
    const guard = lines[n - 1] + (lines[n - 2] ?? '');
    const depth = (code.slice(0, m.index).match(/\{/g) || []).length - (code.slice(0, m.index).match(/\}/g) || []).length;
    if (i > 0) add(m.index, 'context-singleton', `AudioContext #${i + 1} in one unit; share one getAudioContext()`);
    else if (depth > 0 && !/if\s*\(\s*!|\?\?=|\|\|=/.test(guard))
      add(m.index, 'context-singleton', 'new AudioContext() inside a function without a lazy guard; use a singleton');
  });

  for (const b of typedBodies(code)) {
    const bounds = BOUNDS[b.type];
    const at = re => b.text.match(new RegExp(re));
    const vals = {};
    const vDef = at(String.raw`\bvolume\s*=\s*${NUM}`);
    const gains = gainLiterals(b.text, modGains(b.text)).map(g => g.value).filter(v => v > 0.001);
    if (vDef) vals.volume = +vDef[1]; else if (gains.length) vals.volume = Math.max(...gains);
    const dDef = at(String.raw`\bduration\s*=\s*${NUM}`);
    const mods = modGains(b.text);
    const ends = [...b.text.matchAll(new RegExp(String.raw`(\w+)\.gain\.\w+RampToValueAtTime\([^,]+,\s*now\s*\+\s*${NUM}\s*\)`, 'g'))]
      .filter(m => !mods.has(m[1])).map(m => +m[2]);
    if (dDef) vals.duration = +dDef[1]; else if (ends.length) vals.duration = Math.max(...ends);
    const qDef = at(String.raw`\bQ\s*=\s*${NUM}|\.Q\.value\s*=\s*${NUM}|\.Q\.setValueAtTime\(\s*${NUM}`);
    if (qDef) vals.Q = +(qDef[1] || qDef[2] || qDef[3]);
    for (const [k, v] of Object.entries(vals)) {
      const r = bounds[k];
      if (r && (v < r[0] || v > r[1]))
        add(b.index + (/\S/.exec(b.text)?.index ?? 0), 'bounds-per-type', `${b.type} ${k} ${v} outside ${r[0]}–${r[1]}`);
    }
  }
  return found;
}

export function lintText(file, text) {
  return units(file, text).flatMap(u => lintUnit(u.code).map(f => ({ ...f, line: f.line + u.startLine - 1 })));
}

if (process.argv[1] && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href) {
  const files = process.argv.slice(2);
  if (!files.length || files.includes('-h') || files.includes('--help')) {
    console.log(HELP);
    process.exit(files.length ? 0 : 2);
  }
  let n = 0;
  for (const f of files)
    for (const x of lintText(f, readFileSync(f, 'utf8'))) {
      console.log(`${f}:${x.line} — [${x.rule}] ${x.msg}`);
      n++;
    }
  console.log(n ? `FAIL ${n} finding(s) in ${files.length} file(s)` : `ok ${files.length} file(s)`);
  process.exit(n ? 1 : 0);
}
