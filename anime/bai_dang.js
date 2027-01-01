// Post text for YouTube and TikTok, generated from a film script.
// Runs in the browser (window.baiDang, loaded by the anime page for the "Đăng" preview)
// and in Node (require), where the auto-post step of .github/workflows/dang.yml uses it.
// Pure text work: no network, no DOM.
(function (goc) {
  'use strict';
  const GH = {
    ytTitle: 100,          // YouTube: title at most 100 characters
    ytDescBytes: 5000,     // YouTube: description at most 5000 bytes
    ytTags: 500,           // YouTube: all tags together at most 500 characters
    ytHashtags: 15,        // YouTube ignores every hashtag when there are more than 60; keep it short
    shortsGiay: 180,       // Shorts: vertical and at most 3 minutes
    ttCaption: 2200,       // TikTok: caption at most 2200 characters
    ttHashtags: 8,
  };
  const sach = s => String(s || '').normalize('NFC').replace(/\r\n?/g, '\n').replace(/`{3}\w*|`|\*\*|__/g, '').replace(/[“”]/g, '"');
  // YouTube rejects < and > in titles and descriptions
  const boNhon = s => s.replace(/</g, '‹').replace(/>/g, '›');
  const gon = s => s.replace(/[ \t]+/g, ' ').replace(/ *\n */g, '\n').replace(/\n{3,}/g, '\n\n').trim();
  const bytes = s => new TextEncoder().encode(s).length;
  function catChu(s, n) {            // cut at a word boundary, add an ellipsis
    s = s.trim(); if ([...s].length <= n) return s;
    const a = [...s].slice(0, n - 1).join(''), i = a.lastIndexOf(' ');
    return (i > n * 0.6 ? a.slice(0, i) : a).replace(/[\s,.;:!?–-]+$/, '') + '…';
  }
  function catBytes(s, n) { while (bytes(s) > n) s = catChu(s, [...s].length - 20); return s; }
  // "TÔI NGỪNG ĐƯỢC THỜI GIAN" -> "Tôi ngừng được thời gian"; mixed-case text stays as written
  function cauThuong(s) {
    s = s.trim(); const chu = s.replace(/[^\p{L}]/gu, '');
    if (!chu || chu !== chu.toLocaleUpperCase('vi')) return s;
    const t = s.toLocaleLowerCase('vi'); return t.charAt(0).toLocaleUpperCase('vi') + t.slice(1);
  }
  const boDau = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D');
  const theTu = s => boDau(s).toLowerCase().replace(/[^a-z0-9]+/g, '');

  // Read only what the post needs. Same commands as anime/may.js docKB.
  function docKichBan(script) {
    let s = sach(script); const k = { ten: '', khung: [], ket: [], the_gioi: '', sieu: '', ke: [], bai: '', kieu: '' };
    const bd = s.search(/^\s*BÀI ĐĂNG\s*:/im);
    if (bd >= 0) { k.bai = s.slice(bd).replace(/^\s*BÀI ĐĂNG\s*:\s*/i, '').trim(); s = s.slice(0, bd); }
    for (const l0 of s.split('\n')) {
      const l = l0.trim(); let m;
      if ((m = l.match(/^TÊN(?: PHIM)?\s*:\s*(.+)/i))) k.ten = m[1].trim();
      else if ((m = l.match(/^KHUNG\s*:\s*(.+)/i))) k.khung = m[1].split('|').map(x => x.trim()).filter(Boolean).slice(0, 2);
      else if ((m = l.match(/^KẾT\s*:\s*(.+)/i))) k.ket = m[1].split('|').map(x => x.trim()).filter(Boolean);
      else if ((m = l.match(/^THẾ GIỚI\s*:\s*(.+)/i))) k.the_gioi = m[1].trim().toLowerCase();
      else if ((m = l.match(/^SIÊU NĂNG LỰC\s*:\s*(.+)/i))) k.sieu = m[1].trim();
      else if ((m = l.match(/^KIỂU\s*:\s*(.+)/i))) k.kieu = m[1].trim().toLowerCase();
      else if ((m = l.match(/^KỂ\s*:\s*(.+)/i))) k.ke.push(m[1].split('|')[0].trim());
    }
    return k;
  }
  // BÀI ĐĂNG block: "FACEBOOK: …", "TIKTOK: …", "YOUTUBE: …" lines, or plain text
  function docBai(bai) {
    const o = { facebook: '', tiktok: '', youtube: '', khac: '' }; let cur = 'khac';
    for (const l of sach(bai).split('\n')) {
      const m = l.match(/^\s*(FACEBOOK|TIKTOK|YOUTUBE|TIÊU ĐỀ)\s*:\s*(.*)$/i);
      if (m) { cur = { 'TIÊU ĐỀ': 'tieu_de' }[m[1].toUpperCase()] || m[1].toLowerCase(); o[cur] = (o[cur] ? o[cur] + '\n' : '') + m[2]; continue; }
      o[cur] = (o[cur] ? o[cur] + '\n' : '') + l;
    }
    for (const x in o) o[x] = gon(o[x]);
    return o;
  }
  const layHashtag = s => [...String(s).matchAll(/#[\p{L}\p{N}_]+/gu)].map(m => m[0]);
  const boHashtag = s => gon(String(s).replace(/#[\p{L}\p{N}_]+/gu, ''));

  function hashtagChuDe(k, ten) {
    const H = [];
    if (k.the_gioi.startsWith('khối') || k.the_gioi.startsWith('khoi')) H.push('#thegioikhoi', '#hoathinh');
    if (k.sieu) H.push('#sieunangluc');
    if (/cổ tích|cotich/.test(k.kieu)) H.push('#cotich', '#truyencotich');
    if (/du học|duhoc|đài loan/i.test(ten + ' ' + k.ke.join(' '))) H.push('#duhoc', '#duhocsinh');
    H.push('#phimhoathinh', '#chuyenhai');
    const t = theTu(k.sieu || ten);
    if (t.length >= 6 && t.length <= 24) H.push('#' + t);
    return H;
  }
  const duyNhat = L => { const s = new Set(); return L.filter(x => { const k = x.toLowerCase(); if (s.has(k)) return false; s.add(k); return true; }); };

  /**
   * film: { script, title?, bai?, khung: 'doc'|'ngang', seconds }
   * returns { youtube: {title, description, tags, shorts, categoryId}, tiktok: {caption}, hashtags, ket, canh_bao }
   */
  function taoBaiDang(film) {
    film = film || {};
    const k = docKichBan(film.script || ''), b = docBai(film.bai || k.bai), canh_bao = [];
    const ten = sach(film.title || k.ten || '').trim() || 'Phim mới';
    const doc = film.khung !== 'ngang', giay = Number(film.seconds) || 0;
    const shorts = doc && giay > 0 && giay <= GH.shortsGiay;
    if (doc && giay > GH.shortsGiay) canh_bao.push(`Phim dài ${Math.round(giay)} giây, quá 3 phút nên YouTube đăng thành video thường, không vào Shorts.`);
    if (!doc) canh_bao.push('Phim khung ngang: YouTube đăng thành video thường. TikTok vẫn nhận nhưng hiện có viền đen.');

    // hook: the two KHUNG lines read better than the bare title
    const moc = k.khung.length ? k.khung.map(cauThuong).map((x, i) => i ? x.charAt(0).toLocaleLowerCase('vi') + x.slice(1) : x).join('… ') : '';
    let title = b.tieu_de || (moc && [...moc].length <= 90 ? moc : ten);
    title = boNhon(title.replace(/\s+/g, ' ').trim());

    // hashtags: the script's own first, then the topic, then platform tags
    const cuaKB = duyNhat([...layHashtag(b.tiktok), ...layHashtag(b.youtube), ...layHashtag(b.khac)]);
    const chuDe = hashtagChuDe(k, ten);
    const ytH = duyNhat([...(shorts ? ['#Shorts'] : []), ...cuaKB, ...chuDe]).slice(0, GH.ytHashtags);
    const ttH = duyNhat([...cuaKB, ...chuDe, '#xuhuong', '#fyp']).slice(0, GH.ttHashtags);

    const tShorts = shorts && !/#shorts/i.test(title) ? ' #Shorts' : '';
    title = catChu(title, GH.ytTitle - tShorts.length) + tShorts;

    // the KẾT question drives comments; its second part is the call to comment
    // "Bạn đã bị bắt quả tang | bao giờ chưa?" is one question over two lines; "… | Trả lời trong bình luận" is a call
    const keuGoi = x => /bình luận|comment|theo dõi|đăng ký|follow|chia sẻ/i.test(x);
    const hoi = [k.ket[0], ...k.ket.slice(1).filter(x => !keuGoi(x))].filter(Boolean).join(' ');
    const moi = k.ket.slice(1).filter(keuGoi).join(' ');
    const chamCau = x => /[.!?…]$/.test(x) ? x : x + '.', hoa = x => x.charAt(0).toLocaleUpperCase('vi') + x.slice(1);
    const ket = hoi ? `👉 ${chamCau(hoi)}${moi ? ' ' + chamCau(hoa(moi)) : ''}` + (/bình luận|comment/i.test(moi) ? '' : ' Bình luận cho mình biết nhé!') : '👉 Bạn nghĩ sao? Bình luận cho mình biết nhé!';
    const than = boHashtag(b.youtube || b.facebook || b.khac) || k.ke.slice(0, 2).join(' ');
    const yt = [moc && moc !== title.replace(tShorts, '') ? moc : '', than, ket, ytH.join(' ')].filter(Boolean).join('\n\n');
    const description = catBytes(boNhon(gon(yt)), GH.ytDescBytes);

    const tags = []; let dem = 0;
    for (const t of duyNhat([ten, ...(k.sieu ? [k.sieu] : []), ...ytH.map(h => h.slice(1)).filter(h => h.toLowerCase() !== 'shorts'), 'hoạt hình', ...(shorts ? ['Shorts'] : [])])) {
      const n = t.length + (/\s/.test(t) ? 2 : 0) + (tags.length ? 1 : 0);
      if (!t || /[<>]/.test(t) || dem + n > GH.ytTags) continue;
      tags.push(t); dem += n;
    }

    const ttThan = boHashtag(b.tiktok) || (moc || ten);
    let caption = [ttThan, hoi ? hoi : '', ttH.join(' ')].filter(Boolean).join('\n');
    if (caption.length > GH.ttCaption) caption = catChu(caption, GH.ttCaption);
    if (!k.ket.length) canh_bao.push('Kịch bản chưa có dòng KẾT, nên thêm một câu hỏi để người xem bình luận.');

    return { youtube: { title, description, tags, shorts, categoryId: '24' }, tiktok: { caption }, hashtags: { youtube: ytH, tiktok: ttH }, ket: hoi, canh_bao };
  }

  // Clamp whatever the person edited to the platform limits (the worker and the poster call this too)
  function kiemBaiDang(d) {
    d = d || {}; const loi = [];
    const y = d.youtube || {}, t = d.tiktok || {};
    const title = boNhon(String(y.title || '').replace(/\s+/g, ' ').trim());
    if (!title) loi.push('Tiêu đề YouTube đang trống.');
    if ([...title].length > GH.ytTitle) loi.push(`Tiêu đề YouTube dài ${[...title].length} ký tự, tối đa ${GH.ytTitle}.`);
    const description = boNhon(String(y.description || ''));
    if (bytes(description) > GH.ytDescBytes) loi.push(`Mô tả YouTube quá dài (tối đa ${GH.ytDescBytes} byte).`);
    let tags = (Array.isArray(y.tags) ? y.tags : String(y.tags || '').split(',')).map(x => String(x).replace(/[<>#]/g, '').trim()).filter(Boolean);
    let dem = 0; tags = tags.filter(x => { const n = x.length + (/\s/.test(x) ? 2 : 0) + (dem ? 1 : 0); if (dem + n > GH.ytTags) return false; dem += n; return true; });
    const caption = String(t.caption || '');
    if (caption.length > GH.ttCaption) loi.push(`Chú thích TikTok dài ${caption.length} ký tự, tối đa ${GH.ttCaption}.`);
    return { loi, youtube: { ...y, title, description, tags }, tiktok: { ...t, caption } };
  }

  const api = { taoBaiDang, kiemBaiDang, docKichBan, docBai, GIOI_HAN: GH };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else goc.baiDang = api;
})(typeof window !== 'undefined' ? window : globalThis);
