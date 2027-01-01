// Post text generation, platform limits and the worker's posting routes. No network.
//   node tests/dang_bai.cjs
const fs = require('fs'), vm = require('vm'), assert = require('assert/strict'), { webcrypto } = require('crypto');
const { taoBaiDang, kiemBaiDang, GIOI_HAN } = require('../anime/bai_dang.js');
const { dungMeta } = require('../anime/dang_meta.js');
const bytes = s => Buffer.byteLength(s, 'utf8');

// every sample script stays inside the limits
const MAU = vm.runInNewContext(fs.readFileSync('web/src/mau_kich_ban.js', 'utf8').replace('export default', 'module.exports ='), { module: {} });
const scripts = [...MAU.map(m => m.kich_ban), ...fs.readdirSync('anime/mau').map(f => fs.readFileSync('anime/mau/' + f, 'utf8'))];
for (const s of scripts) {
  for (const [khung, seconds] of [['doc', 95], ['doc', 200], ['ngang', 95]]) {
    const b = taoBaiDang({ script: s, khung, seconds });
    assert.ok(b.youtube.title.length > 0 && [...b.youtube.title].length <= 100, b.youtube.title);
    assert.ok(bytes(b.youtube.description) <= 5000);
    assert.ok(b.youtube.tags.reduce((n, t, i) => n + t.length + (/\s/.test(t) ? 2 : 0) + (i ? 1 : 0), 0) <= 500);
    assert.ok(b.tiktok.caption.length <= 2200);
    assert.ok(!/[<>]/.test(b.youtube.title + b.youtube.description));
    assert.equal(b.youtube.shorts, khung === 'doc' && seconds <= 180);
    assert.equal(/#Shorts/.test(b.youtube.title), b.youtube.shorts);
    if (!b.youtube.shorts && khung === 'doc') assert.ok(b.canh_bao.some(x => /3 phút/.test(x)));
    assert.ok(b.youtube.description.includes('👉'), 'closing question drives comments');
  }
}
console.log(`PASS: ${scripts.length} sample scripts stay inside YouTube/TikTok limits`);

// title from KHUNG, closing question from KẾT, BÀI ĐĂNG lines
const kb = `TÊN: Tôi có siêu năng lực ngừng thời gian
THẾ GIỚI: khối
KHUNG: TÔI NGỪNG ĐƯỢC THỜI GIAN | NHƯNG CHỈ 5 GIÂY
SIÊU NĂNG LỰC: Ngừng thời gian 5 giây
KỂ: Sáng hôm đó, tôi tỉnh dậy và có siêu năng lực. | Tôi (ngạc nhiên)
KẾT: Bạn sẽ làm gì với 5 giây? | Trả lời trong bình luận
BÀI ĐĂNG:
FACEBOOK: Năm giây thôi, nhưng đủ để đời tôi rối tung. <b>Bạn thì sao?</b>
TIKTOK: 5 giây có đủ không? #sieunangluc #hai`;
let b = taoBaiDang({ script: kb, khung: 'doc', seconds: 60 });
assert.equal(b.youtube.title, 'Tôi ngừng được thời gian… nhưng chỉ 5 giây #Shorts');
assert.match(b.youtube.description, /Năm giây thôi/);
assert.match(b.youtube.description, /👉 Bạn sẽ làm gì với 5 giây\? Trả lời trong bình luận\./);
assert.ok(!/[<>]/.test(b.youtube.description));
assert.ok(b.hashtags.youtube[0] === '#Shorts' && b.hashtags.youtube.includes('#sieunangluc') && b.hashtags.youtube.includes('#thegioikhoi'));
assert.match(b.tiktok.caption, /^5 giây có đủ không\?\nBạn sẽ làm gì với 5 giây\?\n#sieunangluc #hai /);
assert.equal(b.ket, 'Bạn sẽ làm gì với 5 giây?');
// a two-line question is joined, not treated as a call to comment
b = taoBaiDang({ script: 'TÊN: Thử\nKẾT: Bạn đã bị bắt quả tang | bao giờ chưa?', khung: 'doc', seconds: 30 });
assert.equal(b.ket, 'Bạn đã bị bắt quả tang bao giờ chưa?');
// very long title is cut at a word and still carries #Shorts
b = taoBaiDang({ script: 'TÊN: ' + 'rất dài '.repeat(30) + '\nKẾT: Sao?', khung: 'doc', seconds: 30 });
assert.ok([...b.youtube.title].length <= 100 && b.youtube.title.endsWith('… #Shorts'));
// horizontal film: normal video, no #Shorts
b = taoBaiDang({ script: kb, khung: 'ngang', seconds: 60 });
assert.ok(!b.youtube.shorts && !/#Shorts/i.test(b.youtube.title + b.youtube.description));
// kiemBaiDang flags what the person typed over the limit
let k = kiemBaiDang({ youtube: { title: 'x'.repeat(101), description: 'ả'.repeat(2600), tags: 'a, b' }, tiktok: { caption: 'y'.repeat(2201) } });
assert.equal(k.loi.length, 3);
assert.deepEqual(k.youtube.tags, ['a', 'b']);
console.log('PASS: title from KHUNG, description from BÀI ĐĂNG, question from KẾT, limits enforced');

// dang_meta: edits win, empty edits fall back to generated text, defaults are private / draft
const info = { script: kb, title: 'Tôi có siêu năng lực ngừng thời gian', khung: 'doc', seconds: 60, bai: '' };
let m = dungMeta(info, { nen: ['youtube'], youtube: { title: 'Tiêu đề anh sửa', description: '' } }, 'abc', 'BOONG');
assert.deepEqual(m.loi, []);
assert.equal(m.meta.youtube.title, 'Tiêu đề anh sửa');
assert.match(m.meta.youtube.description, /👉/);
assert.equal(m.meta.youtube.privacy, 'private');
assert.equal(m.meta.tiktok.che_do, 'nhap');
assert.deepEqual(m.meta.nen, ['youtube']);
m = dungMeta(info, { tu_dong: true, nen: ['youtube', 'tiktok'], youtube: { privacy: 'private' } }, 'abc', 'AHTHIRATHE');
assert.equal(m.meta.youtube.title, 'Tôi ngừng được thời gian… nhưng chỉ 5 giây #Shorts');
assert.ok(m.meta.tu_dong && m.meta.kenh === 'AHTHIRATHE');
m = dungMeta(info, { youtube: { title: 'z'.repeat(120) } }, 'abc', 'BOONG');
assert.equal(m.loi.length, 1);
console.log('PASS: auto-post metadata merges edits, defaults to private YouTube and TikTok draft');

// worker routes
let src = fs.readFileSync('web/src/worker.js', 'utf8').replace(/^import .*;.*$/gm, '').replace('export default {', 'globalThis.worker = {').replace(/export class /g, 'class ');
const calls = []; let runs = [];
const fakeFetch = async (url, o = {}) => {
  url = String(url); calls.push({ url, method: o.method || 'GET', body: o.body && JSON.parse(o.body) });
  const J = (d, s = 200) => new Response(JSON.stringify(d), { status: s, headers: { 'content-type': 'application/json' } });
  if (url.endsWith('/releases/tags/am-abc')) return J({ id: 1, assets: [{ id: 7, name: 'phim.mp4' }, { id: 8, name: 'dang.json' }] });
  if (url.endsWith('/releases/tags/am-khong')) return J({}, 404);
  if (url.includes('/actions/workflows/dang.yml/runs')) return J({ workflow_runs: runs });
  if (url.endsWith('/releases/assets/8')) return new Response(JSON.stringify({ lan: [{ luc: '2027-01-01T00:00:00Z', youtube: { ok: true, url: 'https://youtube.com/shorts/x' } }] }), { status: 200 });
  if (url.includes('/actions/secrets')) return J({ secrets: [{ name: 'YT_TOKEN_BOONG' }, { name: 'TIKTOK_SECRET' }, { name: 'TIKTOK_TOKEN' }] });
  return url.includes('/dispatches') ? new Response(null, { status: 204 }) : J({});
};
const c = vm.createContext({ console, Request, Response, Headers, URL, TextEncoder, TextDecoder, Uint8Array, Math, Date, crypto: webcrypto, fetch: fakeFetch, btoa, atob, PAGE: '', KC_PAGE: '', PH_PAGE: '', KT_PAGE: '', AM_PAGE: '', SUA_CANH: '', CHUNG: '', MAU_KB: [] });
vm.runInContext(src, c);
(async () => {
  const hash = Buffer.from(await webcrypto.subtle.digest('SHA-256', new TextEncoder().encode('pw|hdvetay'))).toString('hex');
  const env = { APP_PASSWORD: 'pw', GH_TOKEN: 'dummy', REPO: 'user/repo' };
  const post = (path, body) => c.worker.fetch(new Request('https://example.com' + path, { method: 'POST', headers: { 'content-type': 'application/json', cookie: 'hdvt=' + hash }, body: JSON.stringify(body) }), env);
  const get = path => c.worker.fetch(new Request('https://example.com' + path, { headers: { cookie: 'hdvt=' + hash } }), env);
  const bai = { id: 'abc', nen: ['youtube', 'tiktok'], kenh: 'boong', youtube: { title: 'Tiêu đề', description: 'Mô tả', tags: ['a', '#b'], privacy: 'private' }, tiktok: { caption: 'Chú thích', che_do: 'nhap' } };

  let r = await post('/api/am/dang', { ...bai, thu: true }), d = await r.json();
  assert.equal(r.status, 200, JSON.stringify(d));
  let disp = calls.findLast(x => x.url.includes('/actions/workflows/dang.yml/dispatches'));
  assert.equal(disp.body.inputs.job_id, 'abc'); assert.equal(disp.body.inputs.kenh, 'BOONG'); assert.equal(disp.body.inputs.thu, '1');
  let dang = JSON.parse(disp.body.inputs.dang);
  assert.deepEqual(dang.youtube.tags, ['a', 'b']); assert.equal(dang.tiktok.privacy, 'SELF_ONLY'); assert.equal(dang.youtube.privacy, 'private');

  r = await post('/api/am/dang', { ...bai, youtube: { ...bai.youtube, privacy: 'public' } });
  assert.equal(r.status, 400); assert.match((await r.json()).error, /xác nhận/);
  r = await post('/api/am/dang', { ...bai, youtube: { ...bai.youtube, privacy: 'public' }, cong_khai: true });
  assert.equal(r.status, 200);
  r = await post('/api/am/dang', { ...bai, youtube: { ...bai.youtube, title: 'x'.repeat(101) } });
  assert.equal(r.status, 400);
  r = await post('/api/am/dang', { ...bai, youtube: { ...bai.youtube, publishAt: '2099-01-01T00:00:00Z' } });
  assert.equal(r.status, 400);   // scheduling means going public: private + publishAt is refused
  r = await post('/api/am/dang', { ...bai, youtube: { ...bai.youtube, privacy: 'public', publishAt: '2099-01-01T00:00:00Z' }, cong_khai: true });
  assert.equal(JSON.parse(calls.findLast(x => x.url.includes('/dang.yml/dispatches')).body.inputs.dang).youtube.publishAt, '2099-01-01T00:00:00.000Z');
  r = await post('/api/am/dang', { ...bai, nen: [] });
  assert.equal(r.status, 400);
  r = await post('/api/am/dang', { ...bai, id: 'khong' });
  assert.equal(r.status, 404);
  r = await post('/api/am/dang', { ...bai, kenh: 'x; rm -rf' });
  assert.equal(r.status, 400);

  runs = [{ display_title: 'dang abc', status: 'in_progress', html_url: 'u', created_at: '2027-01-01T01:00:00Z' }];
  d = await (await get('/api/am/dang/abc')).json(); assert.equal(d.state, 'dang');
  runs = [{ display_title: 'dang abc', status: 'completed', conclusion: 'success', created_at: '2026-12-31T23:00:00Z' }];
  d = await (await get('/api/am/dang/abc')).json(); assert.equal(d.state, 'xong'); assert.equal(d.lan[0].youtube.url, 'https://youtube.com/shorts/x');
  runs = [{ display_title: 'dang abc', status: 'completed', conclusion: 'failure', html_url: 'u', created_at: '2027-01-01T02:00:00Z' }];
  d = await (await get('/api/am/dang/abc')).json(); assert.equal(d.state, 'loi');

  d = await (await get('/api/am/dang/cau_hinh')).json();
  assert.deepEqual(d.kenh.map(k => [k.key, k.co]), [['BOONG', true], ['AHTHIRATHE', false]]); assert.equal(d.tiktok, true);

  r = await post('/api/am/tao', { script: 'Đây là một kịch bản thử dài trên hai mươi ký tự.', tu_dang: { nen: ['youtube', 'tiktok'], kenh: 'ahthirathe', yt_privacy: 'public' } });
  assert.equal(r.status, 200);
  const job = JSON.parse(calls.findLast(x => x.url.includes('/actions/workflows/anime.yml/dispatches')).body.inputs.job);
  assert.deepEqual(job.dang, { tu_dong: true, kenh: 'AHTHIRATHE', nen: ['youtube', 'tiktok'], youtube: { privacy: 'private' }, tiktok: { che_do: 'nhap' } });
  r = await post('/api/am/tao', { script: 'Đây là một kịch bản thử dài trên hai mươi ký tự.' });
  assert.equal(JSON.parse(calls.findLast(x => x.url.includes('/actions/workflows/anime.yml/dispatches')).body.inputs.job).dang, undefined);
  console.log('PASS: worker validates posts, asks before public, dispatches dang.yml, reads status, auto-post stays private');
})().catch(e => { console.error(e); process.exit(1); });
