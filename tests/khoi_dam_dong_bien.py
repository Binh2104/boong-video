"""Blocky mode (Thế giới khối), group 2: crowds, the seaside fishing village, a boat coming in, and two leftovers
(a fish is never drawn as a cat, a bottle named in a line is in the hand). Timeline only, no frame renders.
Run: PYTHONIOENCODING=utf-8 python tests/khoi_dam_dong_bien.py   (needs playwright + Chromium)"""
from pathlib import Path
import json, sys
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
SCRIPT = """TÊN: Thử làng chài
THẾ GIỚI: khối
VAI: Tôi = cậu bé áo đỏ; Bé Na = em gái; Bố = bố có râu đội nón lá; Mẹ = mẹ đeo tạp dề; Thầy giáo = thầy giáo đeo kính; Bác Hai = bác trai
CẢNH: Lớp học, sáng | Thầy giáo, Tôi
Thầy giáo (giận): Ai chưa làm bài tập?
KỂ: Cả lớp giơ tay. Không ai dám giấu. | Tôi (xấu hổ)
KỂ: Cả lớp cười ồ lên. | Tôi (xấu hổ)
CẢNH: Bến cá, sáng | Tôi, Bé Na, Bố
KỂ: Sáng hôm sau, ngoài khơi hiện ra một cánh buồm. | Bé Na (ngạc nhiên, chỉ tay)
KỂ: Bố tôi đứng trên thuyền vẫy tay. Cả làng chạy ra đón. | Bố (cười, vẫy tay)
CẢNH: Làng quê, sáng | Mẹ, Bố, Tôi
KỂ: Cả làng im lặng nhìn chai rượu trên tay bố. | Tôi (ngạc nhiên)
CẢNH: Sân nhà, sáng | Tôi, Bác Hai
KỂ: Bác Hai tay cầm chai, cười khà khà. | Tôi (ngạc nhiên)
KỂ: Thuyền của bác chưa về. | Tôi (buồn)
VẼ ĐỒ: cá bống | khuôn: thú | màu: #6a6a78 #f0f0f0
VẼ ĐỒ: cá trê | khuôn: thú | màu: #6a6a78 #f0f0f0
"""
JS = """(s)=>{thuGia(s,{kieu:'khoi',khoi:true});const tl=TL_;const C=id=>tl.canh.find(c=>c.id===id);
 const dd=c=>Object.values(c.P).filter(p=>p.phu),held=(c,n,t)=>{const v=dien_(c.P[n],t).vat;const x=v&&v(t);return x&&x.id;};
 const lop=C('lop_hoc'),bien=C('bai_bien'),lang=C('lang_da'),san=C('san_nha_que');const L=dd(lop),B=dd(bien),G=dd(lang);
 const e=(tl.tau||[])[0],bo=bien&&bien.P['Bố'],q=e&&bo&&dien_(bo,e.t1+1),qb=e&&tauViTri(e,e.t1+1);
 const map={};for(const n of['Làng chài','Bãi biển','Bờ biển','Cầu tàu','Bến cá','Biển','Ngoài khơi','Bến sông','Dưới biển'])map[n]=(timNoi(n)||{}).id;
 const V=Object.values(VAT).filter(v=>v.tu).map(v=>[v.ten,v.khuon]);
 return {map,lop:[L.length,new Set(L.map(p=>p.vai)).size,L.every(p=>p.ngoi&&p.ev[0].cu.includes('ngồi')&&Math.abs(p.huong-Math.PI)<.01),L.every(p=>p.ev.some(x=>x.cu.includes('ngồi')&&(x.cu.includes('giơ tay')||x.cu.includes('giơ cao')))),L.some(p=>p.mat.some(m=>m[1]==='cuoi'))],
  bien:[B.length,new Set(B.map(p=>p.vai)).size,B.every(p=>p.di.length&&p.ev.some(x=>x.cu.includes('chạy'))),B.some(p=>p.ev.some(x=>x.cu.includes('nhảy mừng')||x.cu.includes('vỗ tay'))),tl.am.some(a=>a.ten==='vo_tay')],
  lang:[G.length,G.some(p=>p.mat.some(m=>m[1]==='ngac'))],tau:tl.tau&&tl.tau.length,shot:tl.shots.some(s=>s.tau===e&&s.k==='rong'),rider:q&&[bo.tau===e,q.nang>.15,Math.abs(q.x-qb.rx)<.01,Math.abs(q.z-qb.rz)<.01],
  xen:e&&xenTau({ci:e.ci},e.t0+1,{b:'sang'}).length,early:e&&xenTau({ci:e.ci},e.t0-1,{b:'sang'}),nobody:!tl.canh.some(c=>c!==lop&&c!==bien&&c!==lang&&dd(c).length),
  chai:[held(lang,'Bố',lang.t0+.5),held(san,'Bác Hai',san.t0+.8)],ve:V,tre:timDo('cá trê'),amb:bien&&bien.amb,wide:tl.shots.some(s=>s.lop&&s.k==='rong'&&!s.may&&!(s.ai||[]).length),follow:tl.shots.some(s=>s.tau===e&&s.tauG&&(s.ai||[]).includes('Bố'))};}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=['--allow-file-access-from-files', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    pg = b.new_page(); err = []; pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto((root / 'anime/phim.html').as_uri()); pg.evaluate('san()'); r = pg.evaluate(JS, SCRIPT); b.close()
print(json.dumps(r, ensure_ascii=False))
sea = ['Làng chài', 'Bãi biển', 'Bờ biển', 'Cầu tàu', 'Bến cá', 'Biển', 'Ngoài khơi']
ok = [
    ('no page errors', not err),
    ('seaside names give the beach scene', all(r['map'][n] == 'bai_bien' for n in sea)),
    ('"bến sông" stays the river, "dưới biển" stays underwater', r['map']['Bến sông'] == 'ben_song' and r['map']['Dưới biển'] == 'thuy_cung'),
    ('the beach has sea sounds', r['amb'] == 'bien'),
    ('"cả lớp": the class sits at the desks facing the board, all different', r['lop'][0] == 5 and r['lop'][1] == 5 and r['lop'][2]),
    ('"cả lớp giơ tay": hands up while seated; "cười ồ": they laugh', r['lop'][3] and r['lop'][4]),
    ('"cả làng chạy ra đón": 8 varied villagers run in and cheer, with claps', r['bien'][0] == 8 and r['bien'][1] >= 6 and r['bien'][2] and r['bien'][3] and r['bien'][4]),
    ('"cả làng im lặng nhìn": shocked faces', r['lang'][0] == 8 and r['lang'][1]),
    ('no crowd where none is named', r['nobody']),
    ('"ngoài khơi hiện ra một cánh buồm": one boat comes in, with its wide shot', r['tau'] == 1 and r['shot']),
    ('"Bố tôi đứng trên thuyền": Bố (not "tôi") stands on the deck', r['rider'] and all(r['rider'])),
    ('a shot on the rider while the boat still comes in follows the boat', r['follow']),
    ('the line naming the seated class opens on a wide shot', r['wide']),
    ('boat drawn as sail + hull only once it shows up', r['xen'] == 2 and r['early'] is None),
    ('"thuyền của bác chưa về": no second boat', r['tau'] == 1),
    ('bottle in hand: "chai rượu trên tay bố", "tay cầm chai"', r['chai'] == ['chai', 'chai']),
    ('a fish asked with the animal mould is drawn with the fish mould; a catalog fish is not redrawn', ['cá bống', 'cá'] in r['ve'] and not any(v[0] == 'cá trê' for v in r['ve']) and r['tre'] == 'ca_tre'),
]
bad = [n for n, v in ok if not v]
for n, v in ok: print('ok  ' if v else 'FAIL', n)
print('ERR', err) if err else None
sys.exit(1 if bad else 0)
