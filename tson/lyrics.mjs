// SPDX-License-Identifier: GPL-3.0-only
// Adapted from ytm-rs src/lyrics.rs. Pure, bounded browser model in seconds.
export const MAX_CHARS = 120000;
const stamp = /<(\d{1,3}):([0-5]\d)(?:[.:](\d{1,3}))?>/g;
const seconds = match => Number(match[1]) * 60 + Number(match[2]) + Number('0.' + (match[3] || '0'));

export function parseLrc(text) {
  if (typeof text !== 'string' || text.length > MAX_CHARS) throw Error('Letra demasiado grande.');
  // Preserve T.son's established offset convention. Milliseconds, never seconds.
  const offset = Number(text.match(/\[offset:([+-]?\d+)\]/i)?.[1] || 0) / 1000;
  const lines = [];
  const plain = [];
  for (const raw of text.replace(/^\uFEFF/, '').split(/\r?\n/)) {
    const times = [...raw.matchAll(/\[(\d{1,3}):([0-5]\d)(?:[.:](\d{1,3}))?\]/g)];
    const content = raw.replace(/\[[^\]]*\]/g, '').trim();
    const words = [...content.matchAll(stamp)];
    for (const time of times) {
      const delta = seconds(time) - seconds(times[0]);
      const parts = words.map((word, index) => ({time:Math.max(0, seconds(word) + offset + delta),
        text:content.slice(word.index + word[0].length, words[index + 1]?.index ?? content.length)})).filter(part => part.text);
      lines.push({time:Math.max(0, seconds(time) + offset), text:content.replace(stamp, '').trim(), ...(parts.length ? {parts} : {})});
    }
    if (!times.length && content) plain.push(content);
    if (lines.length > 2000 || plain.length > 2000) throw Error('Letra demasiado grande.');
  }
  lines.sort((a, b) => a.time - b.time);
  return {lines, plain:lines.length ? '' : plain.join('\n')};
}

function clock(value) {
  if (/^\d+(\.\d+)?ms$/.test(value)) return parseFloat(value) / 1000;
  if (/^\d+(\.\d+)?s$/.test(value)) return parseFloat(value);
  if (!/^\d{1,3}:\d{2}(?::\d{2})?(\.\d+)?$/.test(value)) return NaN;
  return value.split(':').reduce((total, part) => total * 60 + Number(part), 0);
}

export function parseTtml(text, Parser = globalThis.DOMParser) {
  if (typeof text !== 'string' || text.length > MAX_CHARS) throw Error('Letra demasiado grande.');
  if (!Parser || /<!DOCTYPE|<!ENTITY/i.test(text)) throw Error('TTML no compatible.');
  const doc = new Parser().parseFromString(text, 'application/xml');
  if (doc.querySelector('parsererror')) throw Error('TTML inválido.');
  const lines = [];
  for (const paragraph of doc.getElementsByTagNameNS('*', 'p')) {
    const time = clock(paragraph.getAttribute('begin') || '');
    if (!Number.isFinite(time)) continue;
    const parts = [...paragraph.getElementsByTagNameNS('*', 'span')].map(span => ({
      time:clock(span.getAttribute('begin') || ''), text:span.textContent || '',
    })).filter(part => Number.isFinite(part.time) && part.text);
    lines.push({time, text:paragraph.textContent || '', ...(parts.length ? {parts} : {})});
    if (lines.length > 2000) throw Error('Letra demasiado grande.');
  }
  lines.sort((a, b) => a.time - b.time);
  return {lines, plain:''};
}

export function parseLyrics(text, format = 'lrc') {
  return format === 'ttml' ? parseTtml(text) : parseLrc(text);
}
