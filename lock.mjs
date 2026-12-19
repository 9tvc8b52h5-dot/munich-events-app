// Keeps the event list behind the APP_PASSWORD secret.
//   node lock.mjs seal   events.json -> events.locked.json (encrypted)
//   node lock.mjs open   events.locked.json -> events.json
import { existsSync, readFileSync, writeFileSync } from 'node:fs';

const mode = process.argv[2];
const password = (process.env.APP_PASSWORD || '').trim();
if (!password) {
  console.log('No APP_PASSWORD secret: running without a password.');
  process.exit(0);
}

const text = new TextEncoder();
const base = await crypto.subtle.importKey('raw', text.encode(password), 'PBKDF2', false, ['deriveKey']);
// The salt and iteration count must match the ones in index.html.
const key = await crypto.subtle.deriveKey(
  { name: 'PBKDF2', hash: 'SHA-256', salt: text.encode('munich-events'), iterations: 600000 },
  base, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
const b64 = bytes => Buffer.from(bytes).toString('base64');
const raw = string => Buffer.from(string, 'base64');

if (mode === 'seal') {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  // Trailing spaces are harmless to JSON.parse and compress to nothing in transit. Padding to a multiple of 256 KiB
  // keeps the size of the file from showing how much is in the list, and a new iv makes every run look different.
  const json = readFileSync('events.json');
  const block = 256 * 1024;
  const padded = Buffer.alloc(Math.ceil((json.length + 1) / block) * block, 0x20);
  json.copy(padded);
  const sealed = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, padded);
  writeFileSync('events.locked.json', JSON.stringify({ locked: 1, iv: b64(iv), data: b64(sealed) }));
  console.log('Event list locked.');
} else if (mode === 'open' && existsSync('events.locked.json')) {
  const box = JSON.parse(readFileSync('events.locked.json', 'utf8'));
  try {
    const plain = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: raw(box.iv) }, key, raw(box.data));
    writeFileSync('events.json', Buffer.from(plain));
  } catch {
    console.log('::warning::The password has changed, so the saved list is rebuilt from scratch.');
  }
}
