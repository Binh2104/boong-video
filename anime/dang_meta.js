// Build the post for anime/dang.py: text generated from the film's info.json (script, title, bai),
// overridden by whatever the person edited in the "Đăng" preview, then clamped to platform limits.
//   node anime/dang_meta.js <info.json> <override.json> <job_id> <kenh> > meta.json
// Exits 2 with the Vietnamese reasons when the edited text breaks a platform limit.
'use strict';
const fs = require('fs'), path = require('path');
const { taoBaiDang, kiemBaiDang } = require(path.join(__dirname, 'bai_dang.js'));

function dungMeta(info, ghi, id, kenh) {
  ghi = ghi || {};
  const goc = taoBaiDang({ script: info.script, title: info.title, bai: info.bai, khung: info.khung, seconds: info.seconds });
  const co = v => v !== undefined && v !== null && !(typeof v === 'string' && !v.trim()) && !(Array.isArray(v) && !v.length);
  const tron = (a, b) => { const o = { ...a }; for (const [k, v] of Object.entries(b || {})) if (co(v)) o[k] = v; return o; };
  const y = tron({ ...goc.youtube, privacy: 'private' }, ghi.youtube);
  const t = tron({ ...goc.tiktok, che_do: 'nhap', privacy: 'SELF_ONLY' }, ghi.tiktok);
  const k = kiemBaiDang({ youtube: y, tiktok: t });
  const nen = (Array.isArray(ghi.nen) ? ghi.nen : ['youtube', 'tiktok']).filter(x => x === 'youtube' || x === 'tiktok');
  return {
    loi: k.loi,
    meta: { id, kenh, nen, khung: info.khung === 'ngang' ? 'ngang' : 'doc', seconds: Number(info.seconds) || 0, tu_dong: !!ghi.tu_dong,
      youtube: k.youtube, tiktok: k.tiktok, canh_bao: goc.canh_bao },
  };
}

if (require.main === module) {
  const [, , fInfo, fGhi, id, kenh] = process.argv;
  const info = JSON.parse(fs.readFileSync(fInfo, 'utf8'));
  let ghi = {}; try { ghi = JSON.parse(fs.readFileSync(fGhi, 'utf8') || '{}'); } catch (e) { ghi = {}; }
  const { loi, meta } = dungMeta(info, ghi, id, kenh);
  if (loi.length) { process.stderr.write(loi.join('\n') + '\n'); process.stdout.write(JSON.stringify({ id, loi: loi.join(' ') })); process.exit(2); }
  process.stdout.write(JSON.stringify(meta));
}
module.exports = { dungMeta };
