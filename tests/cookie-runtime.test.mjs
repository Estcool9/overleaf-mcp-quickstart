import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
const helper = path.resolve('bridge/overleaf-cookie-header-to-jar.mjs');
function run(dir, header, origin = 'https://overleaf.example.org') {
  const target = path.join(dir, 'cookies.txt');
  const result = spawnSync(process.execPath, [helper, target], {
    env: { ...process.env, OVERLEAF_COOKIE_HEADER: header, OVERLEAF_BASE_URL: origin }, encoding: 'utf8',
  });
  return { target, result };
}
test('jar scopes synthetic cookies and restricts permissions', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'overleaf-test-'));
  try {
    const { target, result } = run(dir, 'synthetic=one; second=two');
    assert.equal(result.status, 0);
    assert.match(fs.readFileSync(target, 'utf8'), /overleaf\.example\.org\tFALSE\t\/\tTRUE\t0\tsynthetic\tone/);
    assert.equal(fs.statSync(target).mode & 0o777, 0o600);
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});
test('rejects injection, non-origin URLs, invalid cookie and empty header', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'overleaf-test-'));
  try {
    for (const [header, origin] of [
      ['a=x\r\nb=y','https://overleaf.example.org'], ['a=b','https://overleaf.example.org/path'],
      ['a=b','https://user:pass@overleaf.example.org'], ['invalid','https://overleaf.example.org'],
      ['','https://overleaf.example.org'],
    ]) assert.notEqual(run(dir, header, origin).result.status, 0);
    assert.equal(fs.existsSync(path.join(dir, 'cookies.txt')), false);
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});
test('launcher isolates runtimes and clears inherited cookie', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'overleaf-launcher-'));
  try {
    const fakeCli = path.join(dir, 'fake.cjs');
    fs.writeFileSync(fakeCli, 'console.log(JSON.stringify({home:process.env.HOME,jar:process.env.OVERLEAF_COOKIE_JAR_FILE,hasCookie:!!process.env.OVERLEAF_COOKIE_HEADER}));');
    const invoke = (cookie) => {
      const result = spawnSync('sh',['server/entrypoint.sh'], {
        env: { ...process.env, OVERLEAF_BASE_URL:'https://overleaf.example.org',
          OVERLEAF_RUNTIME_ROOT:path.join(dir,'runtime'), OVERLEAF_COOKIE_HELPER:helper,
          OVERLEAF_MCP_CLI:fakeCli, OVERLEAF_COOKIE_HEADER:cookie }, encoding:'utf8',
      });
      assert.equal(result.status, 0);
      return JSON.parse(result.stdout);
    };
    const a=invoke('synthetic=one'), b=invoke('synthetic=two');
    assert.notEqual(a.home,b.home); assert.notEqual(a.jar,b.jar);
    assert.equal(a.hasCookie,false); assert.equal(b.hasCookie,false);
    assert.equal(fs.existsSync(a.jar),false); assert.equal(fs.existsSync(b.jar),false);
  } finally { fs.rmSync(dir,{recursive:true,force:true}); }
});
