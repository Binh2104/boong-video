"""Blocky mode (Thế giới khối), group 3: camera, grade and captions. Faces first: the person a shot is about faces the
camera, nobody nearer covers their face, head tops stay in frame (below the title while it shows), DỪNG HÌNH is a large
face, no white flash on a hit, the top title only in the hook, key words in the captions, the crowd running in has its
own shot. Camera logic only: the 3D drawing is stubbed out, no frame renders.
Run: PYTHONIOENCODING=utf-8 python tests/khoi_may_mat.py   (needs playwright + Chromium)"""
from pathlib import Path
import json, sys
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
SCRIPT = """TÊN: Làng nói dối là bị cá tát
THẾ GIỚI: khối
KHUNG: Ở LÀNG TÔI | AI NÓI DỐI LÀ BỊ CÁ TÁT
VAI: Tôi = cậu bé Tèo áo đỏ; Bé Na = em gái tóc hai bím áo vàng; Mẹ = mẹ đeo tạp dề; Bố = bố có râu trắng đội nón lá; Chú Ba = chú có râu áo xanh; Thím Ba = thím áo đỏ; Ông = ông nội tóc bạc râu dài
CẢNH: Trong nhà, tối | Chú Ba, Thím Ba
Thím Ba (giận, chỉ tay): Ông đi đâu giờ này mới về?
Chú Ba (cười): Tôi đi họp tổ dân phố mà.
KỂ: Một con cá mập lao qua cửa sổ, tát bốp vào mặt chú. Chú té ngửa. | Chú Ba (sợ)
CẢNH: Sân nhà, chiều | Tôi, Mẹ
Mẹ (giận): Con học bài chưa?
Tôi (cười): Con thuộc hết rồi mẹ ạ.
KỂ: Một con cá trê lao tới, tát bốp. | Tôi (sợ)
DỪNG HÌNH (Tôi): TÈO - VUA NÓI DỐI
CẢNH: Sân nhà, sáng | Ông, Tôi
Ông (cười): Cây này biết chọn người đấy cháu ạ.
Tôi (ngạc nhiên): Thật hả ông?
Ông (cười): Ba năm nay ông chưa nói dối ai.
CẢNH: Bến cá, tối | Tôi, Bé Na
KỂ: Đêm nào bé Na cũng cầm đèn ra bến đợi. | Bé Na (buồn)
Bé Na (buồn): Anh ơi, mai bố có về không?
Tôi (cười): Mai bố về chứ.
KỂ: Một con cá bé xíu vọt lên, tát bốp tôi. | Tôi (buồn)
Bé Na (buồn, lau nước mắt): Anh nói dối nữa đi.
Tôi (lo lắng): Mai bố về mà.
CẢNH: Bến cá, sáng | Tôi, Bé Na, Bố
KỂ: Sáng hôm sau, ngoài khơi hiện ra một cánh buồm. | Bé Na (ngạc nhiên, chỉ tay)
KỂ: Bố tôi đứng trên thuyền vẫy tay. Cả làng chạy ra đón. | Bố (cười, vẫy tay)
CẢNH: Làng quê, sáng | Mẹ, Bố, Tôi
Bố (cười): Tôi bị bão cuốn, trôi dạt ra đảo hoang.
KỂ: Lần này là một con cá voi rơi từ trên trời xuống, tát bốp. | Bố (sợ)
DỪNG HÌNH (Bố): ĐI NHẬU BA NĂM
KẾT: Nếu ở làng bạn, bạn bị tát bao nhiêu lần? | Kể trong bình luận
"""
JS = """(s)=>{thuGia(s,{kieu:'khoi',khoi:true});const tl=TL_;let REC=null;
 window.veCanh=(S,g,cam,L,t,o)=>{REC={cam,L};};for(const f of['veBay','veDan','vePha','veBienKB','tienCanh','qualKB','veBongBoong'])window[f]=()=>{};
 const hr=n=>.30*(n.d.sc||1)*((n.non||(VAI[n.vai]||{}).mu)?1.6:1),bad=[],hook=(tl.mo&&tl.mo.t1)||0;let n=0;
 for(const s of tl.shots){if(!['trung','can','nhom'].includes(s.k)||s.goc==='sau')continue;for(const f of[.2,.5,.85]){const t=s.t0+(s.t1-s.t0)*f;if(t<hook+.05)continue;REC=null;DAU_={};CHU_TAT=1;veKB(t);CHU_TAT=0;if(!REC)continue;
  const{cam,L}=REC,ai=(s.ai||[])[0],X=L.find(n=>n.p.ten===ai&&n.d.J);if(!X)continue;n++;const tc=Math.atan2(cam.x-X.d.vt[0],cam.z-X.d.vt[2]);let df=X.d.yaw-tc;df=Math.abs(Math.atan2(Math.sin(df),Math.cos(df)));
  const walk=(X.p.di||[]).some(m=>t>=m.t&&t<m.t+m.d);if(df>1.1&&!walk&&!X.p.tau)bad.push(['back',+t.toFixed(2),ai,+df.toFixed(2)]);
  const qx=pj(cam,raNgoai(X.d,X.d.J[2]));for(const o of L){if(o===X||!o.d.J||o.p.phu)continue;const q=pj(cam,raNgoai(o.d,o.d.J[2]));if(!(q[2]>qx[2]*1.02))continue;const lim=hr(X)*qx[2]+hr(o)*q[2],dx=Math.abs(q[0]-qx[0]),dy=Math.abs(q[1]-qx[1]);if(dy<lim*1.25&&(lim-dx)/(hr(X)*qx[2])>.35)bad.push(['covered',+t.toFixed(2),ai,o.p.ten]);}
  const D=DAU_[ai];if(D&&D[1]-D[2]*2.1<(khungA(t)>0?280:50))bad.push(['head top',+t.toFixed(2),ai,Math.round(D[1]-D[2]*2.1)]);}}
 const dung=tl.shots.filter(s=>s.k==='dung').map(s=>{veDung(s,.6);const d=TMP_.dau[s.ai[0]];return[s.ai[0],d?Math.round(d[2]):0];});
 const dd={};for(const s of tl.shots)if(s.may&&s.may.k==='doidap')dd[s.ci]=(dd[s.ci]||0)+1;
 const hit=(tl.bay||[]).filter(e=>/^(bay|roi)$/.test(e.k)).map(e=>{const g=G0;g.setTransform(1,0,0,1,0,0);g.fillStyle='#000';g.fillRect(0,0,W,H);DAU_={};CHU_TAT=1;veKB(e.t+.02);CHU_TAT=0;const d=g.getImageData(0,0,W,H).data;let m=0;for(let i=0;i<d.length;i+=64)m+=d[i]+d[i+1]+d[i+2];const S=tl.shots.find(s=>e.t<s.t1);return[+e.t.toFixed(2),!!(S&&S.vb===e),Math.round(m/(d.length/64)/3),DAU_[e.ai]?Math.round(DAU_[e.ai][2]):0];});
 const kw=tl.phude.map(p=>{const W=p.s.split(/\\s+/).filter(Boolean),K=tuKhoa(p,W);return W.filter((w,i)=>K[i]).map(w=>w.toLowerCase().replace(/[^\\p{L}\\p{N} ]/gu,''));}).flat();
 const bien=tl.canh.findIndex(c=>c.id==='bai_bien'&&Object.values(c.P).some(p=>p.phu)),chay=bien>=0?Math.min(...Object.values(tl.canh[bien].P).filter(p=>p.phu&&p.di.length).map(p=>p.di[0].t)):null,ds=tl.shots.find(s=>s.dong);
 return {n,bad,dung,dd,hit,kw,sau:tl.shots.filter(s=>s.goc==='sau').length,dong:ds&&[ds.ci===bien,ds.k,ds.t0<=chay+.1&&ds.t1>=chay+1,!ds.tau],khung:[khungA(.5),khungA(2.5),khungA(5),khungA(40)],het:(()=>{const c=cvs(1024,1024),g=c.getContext('2d');matKhoi(g,'het',{});const A=g.getImageData(0,0,1024,1024).data;const c2=cvs(1024,1024),g2=c2.getContext('2d');matKhoi(g2,'ngac',{});const B=g2.getImageData(0,0,1024,1024).data;let d=0;for(let i=0;i<A.length;i+=40)d+=Math.abs(A[i]-B[i]);return d;})()};}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=['--allow-file-access-from-files', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    pg = b.new_page(); pg.set_default_timeout(0); err = []; pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto((root / 'anime/phim.html').as_uri()); pg.evaluate('san()'); r = pg.evaluate(JS, SCRIPT); b.close()
print(json.dumps({k: v for k, v in r.items() if k != 'kw'}, ensure_ascii=False)); print('kw', r['kw'])
kw = set(r['kw'])
ok = [
    ('no page errors', not err),
    ('enough sampled frames', r['n'] >= 40),
    ('the person a shot is about faces the camera', not [x for x in r['bad'] if x[0] == 'back']),
    ('nobody nearer covers their face', not [x for x in r['bad'] if x[0] == 'covered']),
    ('head tops in frame, under the title while it shows', not [x for x in r['bad'] if x[0] == 'head top']),
    ('DỪNG HÌNH: the named face is large', len(r['dung']) == 2 and all(x[1] >= 105 for x in r['dung'])),
    ('over the shoulder at most once per scene', all(v <= 1 for v in r['dd'].values())),
    ('"con cá mập lao qua cửa sổ" / "cá trê lao tới": no shot from behind the person', r['sau'] == 0),
    ('every flying hit is a close shot on the face, with no white flash', r['hit'] and all(h[1] and h[2] < 30 and h[3] >= 100 for h in r['hit'])),
    ('the top title shows in the hook only', r['khung'][0] == 1 and r['khung'][1] == 1 and r['khung'][2] == 0 and r['khung'][3] == 0),
    ('key words: hits, names, numbers, the flying thing', {'bốp', 'tát', 'bé', 'na', 'cá', 'mập', 'voi', 'ba', 'năm'} <= kw and 'con' not in kw and 'đi' not in kw),
    ('"cả làng chạy ra đón": a wide shot of the crowd running in', r['dong'] and all(r['dong'])),
    ('the cheer face is not the surprise face', r['het'] > 20000),
]
bad = [n for n, v in ok if not v]
for n, v in ok: print('ok  ' if v else 'FAIL', n)
print('ERR', err) if err else None
sys.exit(1 if bad else 0)
