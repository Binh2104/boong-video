"""Post a finished film to YouTube (Data API v3, resumable upload) and TikTok (Content Posting API).

Runs in .github/workflows/dang.yml. Standard library only.

    python anime/dang.py --meta dang.json --video phim.mp4 --out ket_qua.json [--thu]

--thu (dry run) builds every request and writes them to the result, but sends nothing:
no token refresh, no upload. Tokens in the printed requests are redacted.

Credentials come from the environment (GitHub Actions secrets, never from the repo):
  YT_TOKEN       the whole token JSON the Google auth script saved (refresh_token, client_id, client_secret)
  TIKTOK_SECRET  {"client_key": ..., "client_secret": ...}
  TIKTOK_TOKEN   {"access_token": ..., "refresh_token": ..., "scope": ...}
If TikTok hands back a new refresh token, it is written to --tiktok-token-moi so the
workflow can store it again.

meta (dang.json):
  {"id": "...", "nen": ["youtube", "tiktok"], "kenh": "BOONG", "seconds": 95, "khung": "doc",
   "youtube": {"title", "description", "tags": [], "privacy": "private|unlisted|public", "categoryId", "publishAt"},
   "tiktok": {"caption", "che_do": "nhap|dang", "privacy": "SELF_ONLY|MUTUAL_FOLLOW_FRIENDS|FOLLOWER_OF_CREATOR|PUBLIC_TO_EVERYONE"}}
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

YT_TOKEN_URL = "https://oauth2.googleapis.com/token"
YT_UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
YT_CHUNK = 8 * 1024 * 1024                  # multiple of 256 KiB, as resumable upload requires
TT_TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
TT_INBOX_INIT = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"
TT_DIRECT_INIT = "https://open.tiktokapis.com/v2/post/publish/video/init/"
TT_CREATOR = "https://open.tiktokapis.com/v2/post/publish/creator_info/query/"
TT_STATUS = "https://open.tiktokapis.com/v2/post/publish/status/fetch/"
TT_MAX_SINGLE = 64 * 1024 * 1024
TT_CHUNK = 10 * 1024 * 1024

YT_TITLE_MAX = 100
YT_DESC_MAX_BYTES = 5000
YT_TAGS_MAX = 500
TT_CAPTION_MAX = 2200
SHORTS_MAX_SECONDS = 180
YT_PRIVACY = ("private", "unlisted", "public")
TT_PRIVACY = ("SELF_ONLY", "MUTUAL_FOLLOW_FRIENDS", "FOLLOWER_OF_CREATOR", "PUBLIC_TO_EVERYONE")


class LoiDang(Exception):
    """An error with a Vietnamese message the page can show as is."""


# ---------------------------------------------------------------- network
class Mang:
    """Sends HTTP requests. Returns (status, headers, body_bytes); never raises on HTTP status."""

    def gui(self, method, url, headers=None, body=None, timeout=120):
        req = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
        except urllib.error.HTTPError as e:
            return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()


def an_token(h):
    h = dict(h or {})
    if "Authorization" in h:
        h["Authorization"] = "Bearer ***"
    return h


def an_form(body):
    q = urllib.parse.parse_qs(body.decode("utf-8"))
    return {k: ("***" if k in ("client_secret", "refresh_token", "code", "client_id", "client_key") else v[0]) for k, v in q.items()}


class ChayThu(Mang):
    """Dry run: records every request and answers with a plausible success, sends nothing."""

    def __init__(self):
        self.yeu_cau = []

    def gui(self, method, url, headers=None, body=None, timeout=120):
        rec = {"method": method, "url": url, "headers": an_token(headers)}
        if body is not None:
            ct = (headers or {}).get("Content-Type", "")
            if ct.startswith("application/json"):
                rec["json"] = json.loads(body.decode("utf-8"))
            elif ct.startswith("application/x-www-form-urlencoded"):
                rec["form"] = an_form(body)
            else:
                rec["bytes"] = len(body)
        self.yeu_cau.append(rec)
        if url == YT_UPLOAD_URL:
            return 200, {"location": "https://upload.example/yt-session"}, b""
        if url.startswith("https://upload.example/yt-session"):
            meta = {"id": "THU_KHONG_GUI", "status": {"privacyStatus": "private", "uploadStatus": "uploaded"}}
            return 200, {}, json.dumps(meta).encode()
        if url == TT_CREATOR:
            return 200, {}, json.dumps({"data": {"privacy_level_options": list(TT_PRIVACY), "max_video_post_duration_sec": 600}, "error": {"code": "ok"}}).encode()
        if url in (TT_INBOX_INIT, TT_DIRECT_INIT):
            return 200, {}, json.dumps({"data": {"publish_id": "thu_khong_gui", "upload_url": "https://upload.example/tt"}, "error": {"code": "ok"}}).encode()
        if url.startswith("https://upload.example/tt"):
            return 201, {}, b""
        if url == TT_STATUS:
            return 200, {}, json.dumps({"data": {"status": "SEND_TO_USER_INBOX"}, "error": {"code": "ok"}}).encode()
        return 200, {}, b"{}"


def doc_json(body):
    try:
        return json.loads(body.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return {"raw": body[:300].decode("utf-8", "replace")}


# ---------------------------------------------------------------- YouTube
YT_LOI = {
    "quotaExceeded": "Hết hạn mức YouTube API hôm nay. Hạn mức đặt lại lúc 0 giờ giờ Mỹ (khoảng 14 đến 15 giờ chiều giờ Việt Nam). Đăng lại sau giờ đó, hoặc xin Google tăng hạn mức.",
    "uploadLimitExceeded": "Kênh đã đăng quá số video YouTube cho phép trong ngày. Để mai đăng tiếp.",
    "rateLimitExceeded": "YouTube báo gửi quá nhanh. Đợi vài phút rồi bấm đăng lại.",
    "userRateLimitExceeded": "YouTube báo gửi quá nhanh. Đợi vài phút rồi bấm đăng lại.",
    "invalidTitle": "YouTube không nhận tiêu đề này (trống, quá 100 ký tự hoặc có ký tự lạ).",
    "invalidDescription": "YouTube không nhận mô tả này (quá dài hoặc có ký tự < >).",
    "invalidTags": "YouTube không nhận thẻ từ khoá (tổng quá 500 ký tự).",
    "invalidCategoryId": "Mục thể loại YouTube không hợp lệ.",
    "youtubeSignupRequired": "Tài khoản Google này chưa có kênh YouTube.",
    "forbidden": "YouTube từ chối: token không có quyền đăng lên kênh này.",
    "insufficientPermissions": "Token YouTube thiếu quyền youtube.upload. Cần kết nối lại kênh.",
    "invalidPublishAt": "Giờ hẹn đăng không hợp lệ (phải ở tương lai, định dạng ISO 8601).",
}


def yt_loi(status, body):
    d = doc_json(body)
    err = d.get("error")
    if isinstance(err, str):                                # token endpoint: {"error": "invalid_grant"}
        if err == "invalid_grant":
            return ("Token YouTube hết hạn hoặc đã bị thu hồi. Chạy lại bước kết nối kênh rồi cập nhật secret. "
                    "Nếu dự án Google Cloud đang ở chế độ Testing thì token chỉ sống 7 ngày: chuyển sang In production.")
        return f"Google từ chối token ({err}): {d.get('error_description', '')}".strip()
    errs = (err or {}).get("errors") or [{}]
    reason = errs[0].get("reason", "")
    if reason in YT_LOI:
        return YT_LOI[reason]
    if status == 401:
        return "Token YouTube không còn hợp lệ. Kết nối lại kênh."
    msg = (err or {}).get("message") or d.get("raw") or ""
    return f"YouTube báo lỗi {status}{' (' + reason + ')' if reason else ''}: {msg}"[:400]


def yt_body(meta):
    y = meta.get("youtube") or {}
    title = " ".join(str(y.get("title", "")).replace("<", "‹").replace(">", "›").split())
    if not title:
        raise LoiDang("Tiêu đề YouTube đang trống.")
    if len(title) > YT_TITLE_MAX:
        raise LoiDang(f"Tiêu đề YouTube dài {len(title)} ký tự, tối đa {YT_TITLE_MAX}.")
    desc = str(y.get("description", "")).replace("<", "‹").replace(">", "›")
    if len(desc.encode("utf-8")) > YT_DESC_MAX_BYTES:
        raise LoiDang(f"Mô tả YouTube quá {YT_DESC_MAX_BYTES} byte.")
    tags, n = [], 0
    for t in y.get("tags") or []:
        t = str(t).replace("<", "").replace(">", "").replace("#", "").strip()
        w = len(t) + (2 if " " in t else 0) + (1 if tags else 0)
        if t and n + w <= YT_TAGS_MAX:
            tags.append(t)
            n += w
    privacy = y.get("privacy") or "private"
    if privacy not in YT_PRIVACY:
        raise LoiDang("Chế độ hiển thị YouTube không hợp lệ.")
    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
    if y.get("publishAt") and privacy == "public":     # publishAt makes a private video public at that time
        status["publishAt"] = y["publishAt"]
        status["privacyStatus"] = "private"             # scheduled videos must be private until publishAt
    return {
        "snippet": {"title": title, "description": desc, "tags": tags, "categoryId": str(y.get("categoryId") or "24"),
                    "defaultLanguage": "vi", "defaultAudioLanguage": "vi"},
        "status": status,
    }


def yt_token(mang, tok):
    for k in ("refresh_token", "client_id", "client_secret"):
        if not tok.get(k):
            raise LoiDang(f"Secret YouTube thiếu {k}. Dán nguyên nội dung file token JSON của kênh vào secret.")
    form = urllib.parse.urlencode({"client_id": tok["client_id"], "client_secret": tok["client_secret"],
                                   "refresh_token": tok["refresh_token"], "grant_type": "refresh_token"}).encode()
    st, _, body = mang.gui("POST", YT_TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"}, form)
    if st != 200:
        raise LoiDang(yt_loi(st, body))
    d = doc_json(body)
    return d.get("access_token") or "THU"


def dang_youtube(mang, meta, video, size, tok):
    body = yt_body(meta)
    khung, giay = meta.get("khung", "doc"), float(meta.get("seconds") or 0)
    shorts = khung != "ngang" and 0 < giay <= SHORTS_MAX_SECONDS
    canh_bao = []
    if khung != "ngang" and giay > SHORTS_MAX_SECONDS:
        canh_bao.append("Phim quá 3 phút nên YouTube xếp thành video thường, không vào Shorts.")
    access = yt_token(mang, tok)
    auth = {"Authorization": f"Bearer {access}"}
    st, h, b = mang.gui("POST", YT_UPLOAD_URL, {**auth, "Content-Type": "application/json; charset=UTF-8",
                                                "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"},
                        json.dumps(body, ensure_ascii=False).encode("utf-8"))
    if st != 200 or not h.get("location"):
        raise LoiDang(yt_loi(st, b))
    phien = h["location"]
    start, res = 0, None
    with (open(video, "rb") if video else _Rong(size)) as f:
        while start < size:
            chunk = f.read(YT_CHUNK)
            end = start + len(chunk) - 1
            for thu_lai in range(4):
                st, h, b = mang.gui("PUT", phien, {**auth, "Content-Type": "video/mp4", "Content-Length": str(len(chunk)),
                                                   "Content-Range": f"bytes {start}-{end}/{size}"}, chunk, timeout=300)
                if st < 500:
                    break
                time.sleep(2 ** thu_lai)
            if st == 308:                               # chunk stored, ask for the next one
                rng = h.get("range", "")
                start = int(rng.split("-")[-1]) + 1 if rng else start + len(chunk)
                f.seek(start)
                continue
            if st in (200, 201):
                res = doc_json(b)
                break
            raise LoiDang(yt_loi(st, b))
    if not res or not res.get("id"):
        raise LoiDang("YouTube nhận hết dữ liệu nhưng không trả mã video.")
    vid = res["id"]
    rst = res.get("status") or {}
    if rst.get("uploadStatus") in ("rejected", "failed"):
        raise LoiDang(f"YouTube từ chối video: {rst.get('rejectionReason') or rst.get('failureReason')}")
    muon, duoc = body["status"]["privacyStatus"], rst.get("privacyStatus", body["status"]["privacyStatus"])
    if muon != "private" and duoc == "private":
        canh_bao.append("YouTube khoá video ở chế độ Riêng tư: dự án Google Cloud chưa qua kiểm duyệt (audit) của YouTube API. "
                        "Mở YouTube Studio để đổi, hoặc gửi đơn kiểm duyệt.")
    return {"ok": True, "video_id": vid, "url": (f"https://youtube.com/shorts/{vid}" if shorts else f"https://youtu.be/{vid}"),
            "studio": f"https://studio.youtube.com/video/{vid}/edit", "privacy": duoc, "shorts": shorts,
            "hen_gio": body["status"].get("publishAt"), "kenh": meta.get("kenh"), "canh_bao": canh_bao}


class _Rong:
    """Stands in for the video file in a dry run without one: zero bytes of the right size."""

    def __init__(self, size):
        self.size, self.pos = size, 0

    def read(self, n):
        n = max(0, min(n, self.size - self.pos))
        self.pos += n
        return bytes(n)

    def seek(self, p):
        self.pos = p

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


# ---------------------------------------------------------------- TikTok
TT_LOI = {
    "access_token_invalid": "Token TikTok hết hạn hoặc bị thu hồi. Đăng nhập TikTok lại rồi cập nhật secret TIKTOK_TOKEN.",
    "scope_not_authorized": "Token TikTok chưa được cấp quyền này (đăng thẳng cần video.publish, vào hộp nháp cần video.upload).",
    "unaudited_client_can_only_post_to_private_accounts": "App TikTok chưa qua kiểm duyệt: chỉ đăng được khi tài khoản TikTok để riêng tư, và video ở chế độ Chỉ mình tôi. Dùng chế độ Vào hộp nháp, hoặc gửi app đi kiểm duyệt.",
    "spam_risk_too_many_posts": "TikTok báo tài khoản đăng quá nhiều trong ngày. Để mai đăng tiếp.",
    "spam_risk_too_many_pending_share": "Hộp nháp TikTok đang có quá nhiều video chờ (tối đa 5 trong 24 giờ). Mở app TikTok đăng hoặc xoá bớt nháp.",
    "spam_risk_user_banned_from_posting": "TikTok đang tạm cấm tài khoản này đăng bài.",
    "reached_active_user_cap": "App TikTok đã đạt giới hạn số người dùng mỗi ngày (app chưa kiểm duyệt).",
    "rate_limit_exceeded": "TikTok báo gửi quá nhanh. Đợi một phút rồi thử lại.",
    "privacy_level_option_mismatch": "Chế độ hiển thị TikTok đã chọn không có trong danh sách tài khoản này cho phép.",
    "invalid_params": "TikTok không nhận thông tin gửi lên (kích thước video, chú thích hoặc chế độ hiển thị).",
    "duration_too_long": "Video dài hơn mức TikTok cho tài khoản này.",
}


def tt_loi(status, body):
    d = doc_json(body)
    e = d.get("error")
    if isinstance(e, str):                              # oauth endpoint
        if e == "invalid_grant":
            return "Refresh token TikTok hết hạn hoặc đã bị dùng chỗ khác. Đăng nhập TikTok lại rồi cập nhật secret TIKTOK_TOKEN."
        return f"TikTok từ chối token ({e}): {d.get('error_description', '')}".strip()
    code = (e or {}).get("code", "")
    if code in TT_LOI:
        return TT_LOI[code]
    return f"TikTok báo lỗi {status} ({code or 'không rõ'}): {(e or {}).get('message') or d.get('raw', '')}"[:400]


def tt_ok(status, body):
    d = doc_json(body)
    return status == 200 and (d.get("error") or {}).get("code", "ok") == "ok", d


def tt_chia(size):
    """TikTok FILE_UPLOAD chunking: one chunk up to 64 MB, else 10 MB chunks with the remainder in the last one."""
    if size <= 0:
        raise LoiDang("Tệp video rỗng.")
    if size <= TT_MAX_SINGLE:
        return size, 1
    return TT_CHUNK, size // TT_CHUNK


def tt_token(mang, sec, tok):
    if not sec.get("client_key") or not sec.get("client_secret"):
        raise LoiDang("Secret TIKTOK_SECRET thiếu client_key hoặc client_secret.")
    if not tok.get("refresh_token"):
        raise LoiDang("Secret TIKTOK_TOKEN thiếu refresh_token.")
    form = urllib.parse.urlencode({"client_key": sec["client_key"], "client_secret": sec["client_secret"],
                                   "grant_type": "refresh_token", "refresh_token": tok["refresh_token"]}).encode()
    st, _, b = mang.gui("POST", TT_TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"}, form)
    d = doc_json(b)
    if st != 200 or not d.get("access_token"):
        if isinstance(mang, ChayThu):
            return {**tok, "access_token": "THU"}, False
        raise LoiDang(tt_loi(st, b))
    d["obtained_at"] = int(time.time())
    return {**tok, **d}, d.get("refresh_token") not in (None, tok.get("refresh_token"))


def dang_tiktok(mang, meta, video, size, sec, tok, cho=2.0, giu=None):
    t = meta.get("tiktok") or {}
    che_do = t.get("che_do") or "nhap"
    caption = str(t.get("caption") or "")
    if len(caption) > TT_CAPTION_MAX:
        raise LoiDang(f"Chú thích TikTok dài {len(caption)} ký tự, tối đa {TT_CAPTION_MAX}.")
    scope = str(tok.get("scope", ""))
    if che_do == "dang" and scope and "video.publish" not in scope:
        raise LoiDang("Token TikTok hiện chỉ có quyền video.upload (đẩy vào hộp nháp). Muốn đăng thẳng cần bật "
                      "Direct Post trong app TikTok, xin quyền video.publish rồi đăng nhập lại.")
    tok_moi, doi = tt_token(mang, sec, tok)
    if doi and giu is not None:                         # keep a rotated refresh token even if a later step fails
        giu["tok"] = tok_moi
    auth = {"Authorization": f"Bearer {tok_moi['access_token']}", "Content-Type": "application/json; charset=UTF-8"}
    chunk_size, n = tt_chia(size)
    src = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk_size, "total_chunk_count": n}
    canh_bao = []
    if che_do == "dang":
        st, _, b = mang.gui("POST", TT_CREATOR, auth, b"{}")
        ok, d = tt_ok(st, b)
        if not ok:
            raise LoiDang(tt_loi(st, b))
        info = d.get("data") or {}
        privacy = t.get("privacy") or "SELF_ONLY"
        if privacy not in TT_PRIVACY:
            raise LoiDang("Chế độ hiển thị TikTok không hợp lệ.")
        cho_phep = info.get("privacy_level_options") or []
        if cho_phep and privacy not in cho_phep:
            raise LoiDang(f"Tài khoản TikTok chỉ cho chọn: {', '.join(cho_phep)}.")
        toi_da = info.get("max_video_post_duration_sec")
        if toi_da and float(meta.get("seconds") or 0) > toi_da:
            raise LoiDang(f"Video dài hơn {toi_da} giây, mức tối đa TikTok cho tài khoản này.")
        body = {"post_info": {"title": caption, "privacy_level": privacy, "disable_duet": False, "disable_comment": False,
                              "disable_stitch": False, "video_cover_timestamp_ms": 1000},
                "source_info": src}
        url = TT_DIRECT_INIT
    else:
        body, url = {"source_info": src}, TT_INBOX_INIT
        canh_bao.append("Video vào Hộp thư (nháp) của app TikTok: mở app, dán chú thích rồi bấm đăng. Chế độ nháp không gửi kèm chú thích.")
    st, _, b = mang.gui("POST", url, auth, json.dumps(body, ensure_ascii=False).encode("utf-8"))
    ok, d = tt_ok(st, b)
    if not ok:
        raise LoiDang(tt_loi(st, b))
    pid, up = d["data"]["publish_id"], d["data"]["upload_url"]
    with (open(video, "rb") if video else _Rong(size)) as f:
        for i in range(n):
            start = i * chunk_size
            ln = chunk_size if i < n - 1 else size - start
            f.seek(start)
            chunk = f.read(ln)
            st, _, b = mang.gui("PUT", up, {"Content-Type": "video/mp4", "Content-Length": str(len(chunk)),
                                            "Content-Range": f"bytes {start}-{start + len(chunk) - 1}/{size}"}, chunk, timeout=300)
            if st not in (200, 201, 206):
                raise LoiDang(f"Gửi video lên TikTok bị lỗi {st} ở phần {i + 1}/{n}.")
    trang_thai, post_ids = "PROCESSING_UPLOAD", []
    for _ in range(40):
        st, _, b = mang.gui("POST", TT_STATUS, auth, json.dumps({"publish_id": pid}).encode())
        ok, d = tt_ok(st, b)
        if not ok:
            break
        dd = d.get("data") or {}
        trang_thai = dd.get("status", trang_thai)
        if trang_thai == "FAILED":
            raise LoiDang(f"TikTok xử lý video thất bại: {dd.get('fail_reason', 'không rõ')}")
        if trang_thai in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"):
            post_ids = dd.get("publicaly_available_post_id") or []
            break
        time.sleep(cho)
    if che_do == "dang" and (t.get("privacy") or "SELF_ONLY") == "SELF_ONLY":
        canh_bao.append("Đã đăng ở chế độ Chỉ mình tôi. Mở app TikTok để đổi sang Công khai khi muốn.")
    return {"ok": True, "che_do": che_do, "publish_id": pid, "trang_thai": trang_thai, "post_ids": post_ids,
            "url": f"https://www.tiktok.com/video/{post_ids[0]}" if post_ids else None,
            "caption": caption, "canh_bao": canh_bao}, (tok_moi if doi else None)


# ---------------------------------------------------------------- main
def doc_secret(ten):
    v = os.environ.get(ten, "").strip()
    if not v:
        return None
    try:
        return json.loads(v)
    except ValueError:
        raise LoiDang(f"Secret {ten} không phải JSON. Dán nguyên nội dung file .json vào secret.")


def chay(meta, video, size, mang, thu, tiktok_token_moi=None, cho=2.0):
    kq = {"id": meta.get("id"), "luc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "thu": thu,
          # which secrets this run can see (yes/no only), so a misplaced secret is easy to spot
          "co_secret": {f"YT_TOKEN_{meta.get('kenh', 'BOONG')}": bool(os.environ.get("YT_TOKEN", "").strip()),
                        "TIKTOK_SECRET": bool(os.environ.get("TIKTOK_SECRET", "").strip()),
                        "TIKTOK_TOKEN": bool(os.environ.get("TIKTOK_TOKEN", "").strip())}}
    if os.environ.get("O_VARIABLES") == "1":
        kq["canh_bao"] = ["Token đang nằm ở thẻ Variables (ai xem kho cũng đọc được). Chuyển sang thẻ Secrets rồi xoá bản ở Variables."]
    nen = [x for x in (meta.get("nen") or []) if x in ("youtube", "tiktok")]
    giu = {}
    if not nen:
        raise LoiDang("Chưa chọn nơi đăng.")
    for x in nen:
        try:
            if x == "youtube":
                tok = doc_secret("YT_TOKEN") or ({"refresh_token": "thu", "client_id": "thu", "client_secret": "thu"} if thu else None)
                if not tok:
                    raise LoiDang(f"Máy đăng không thấy secret YT_TOKEN_{meta.get('kenh', 'BOONG')}. Secret phải nằm ở kho này: Settings → Secrets and variables → Actions → thẻ Secrets → Repository secrets.")
                kq["youtube"] = dang_youtube(mang, meta, video, size, tok)
            else:
                sec = doc_secret("TIKTOK_SECRET") or ({"client_key": "thu", "client_secret": "thu"} if thu else None)
                tok = doc_secret("TIKTOK_TOKEN") or ({"refresh_token": "thu", "scope": "video.upload,video.publish"} if thu else None)
                if not sec or not tok:
                    raise LoiDang("Máy đăng không thấy secret TIKTOK_SECRET hoặc TIKTOK_TOKEN. Secret phải nằm ở kho này: Settings → Secrets and variables → Actions → thẻ Secrets → Repository secrets.")
                kq["tiktok"], _ = dang_tiktok(mang, meta, video, size, sec, tok, cho, giu)
        except LoiDang as e:
            kq[x] = {"ok": False, "loi": str(e)}
        except Exception as e:                          # network trouble etc.: report, keep going with the other platform
            kq[x] = {"ok": False, "loi": f"Lỗi khi đăng: {type(e).__name__}: {str(e)[:200]}"}
    if giu.get("tok") and tiktok_token_moi and not thu:
        with open(tiktok_token_moi, "w", encoding="utf-8") as f:
            json.dump(giu["tok"], f)
    if thu:
        kq["yeu_cau"] = mang.yeu_cau
    return kq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", required=True)
    ap.add_argument("--video")
    ap.add_argument("--size", type=int, help="video size for a dry run without the file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--thu", action="store_true", help="dry run: build the requests, send nothing")
    ap.add_argument("--tiktok-token-moi")
    a = ap.parse_args()
    with open(a.meta, encoding="utf-8") as f:
        meta = json.load(f)
    size = os.path.getsize(a.video) if a.video else (a.size or 0)
    if not size:
        raise SystemExit("Không có video.")
    mang = ChayThu() if a.thu else Mang()
    try:
        kq = chay(meta, a.video, size, mang, a.thu, a.tiktok_token_moi)
    except LoiDang as e:
        kq = {"id": meta.get("id"), "thu": a.thu, "loi": str(e)}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(kq, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in kq.items() if k != "yeu_cau"}, ensure_ascii=False, indent=1))
    if a.thu:
        print(f"Chạy thử: {len(kq.get('yeu_cau', []))} yêu cầu đã dựng, không gửi gì.")


if __name__ == "__main__":
    main()
