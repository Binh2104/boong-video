"""anime/dang.py without network: dry-run requests, chunking, and Vietnamese error messages.

    python tests/dang_thu.py
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "anime"))
import dang  # noqa: E402

META = {"id": "abc", "nen": ["youtube", "tiktok"], "kenh": "BOONG", "khung": "doc", "seconds": 60,
        "youtube": {"title": "Tôi ngừng được thời gian <5 giây> #Shorts", "description": "Mô tả", "tags": ["a b", "#c"], "privacy": "private"},
        "tiktok": {"caption": "Chú thích #hai", "che_do": "nhap"}}


class Kich(dang.Mang):
    """Scripted responses: list of (url_prefix, status, headers, body_dict)."""

    def __init__(self, tra):
        self.tra, self.da = list(tra), []

    def gui(self, method, url, headers=None, body=None, timeout=120):
        self.da.append((method, url, dict(headers or {}), len(body or b"")))
        for i, (pre, st, h, b) in enumerate(self.tra):
            if url.startswith(pre):
                self.tra.pop(i)
                return st, h, json.dumps(b).encode() if isinstance(b, dict) else b
        raise AssertionError("unexpected request " + url)


def test_dry_run():
    for k in ("YT_TOKEN", "TIKTOK_SECRET", "TIKTOK_TOKEN"):
        os.environ.pop(k, None)
    m = dang.ChayThu()
    kq = dang.chay(META, None, 3_000_000, m, True, cho=0)
    assert kq["youtube"]["ok"] and kq["tiktok"]["ok"], kq
    assert kq["youtube"]["shorts"] and kq["youtube"]["url"] == "https://youtube.com/shorts/THU_KHONG_GUI"
    urls = [r["url"] for r in kq["yeu_cau"]]
    assert urls[0] == dang.YT_TOKEN_URL and urls[1] == dang.YT_UPLOAD_URL
    init = kq["yeu_cau"][1]
    assert init["headers"]["Authorization"] == "Bearer ***"
    assert init["headers"]["X-Upload-Content-Length"] == "3000000"
    assert init["json"]["snippet"]["title"] == "Tôi ngừng được thời gian ‹5 giây› #Shorts"      # no < > for YouTube
    assert init["json"]["snippet"]["tags"] == ["a b", "c"]
    assert init["json"]["status"] == {"privacyStatus": "private", "selfDeclaredMadeForKids": False}
    assert kq["yeu_cau"][0]["form"]["refresh_token"] == "***"
    put = kq["yeu_cau"][2]
    assert put["method"] == "PUT" and put["headers"]["Content-Range"] == "bytes 0-2999999/3000000"
    tt = [r for r in kq["yeu_cau"] if r["url"] == dang.TT_INBOX_INIT][0]
    assert tt["json"] == {"source_info": {"source": "FILE_UPLOAD", "video_size": 3000000, "chunk_size": 3000000, "total_chunk_count": 1}}
    assert dang.TT_DIRECT_INIT not in urls                                 # default is the draft inbox
    assert any("hộp nháp" in x.lower() or "Hộp thư" in x for x in kq["tiktok"]["canh_bao"])
    print("PASS: dry run builds YouTube resumable + TikTok inbox requests, sends nothing, redacts tokens")


def test_scheduled_and_direct_post():
    meta = json.loads(json.dumps(META))
    meta["youtube"]["privacy"] = "public"
    meta["youtube"]["publishAt"] = "2030-01-01T10:00:00Z"
    meta["tiktok"]["che_do"] = "dang"
    m = dang.ChayThu()
    kq = dang.chay(meta, None, 1000, m, True, cho=0)
    init = [r for r in kq["yeu_cau"] if r["url"] == dang.YT_UPLOAD_URL][0]
    assert init["json"]["status"]["privacyStatus"] == "private" and init["json"]["status"]["publishAt"] == "2030-01-01T10:00:00Z"
    direct = [r for r in kq["yeu_cau"] if r["url"] == dang.TT_DIRECT_INIT][0]
    assert direct["json"]["post_info"]["privacy_level"] == "SELF_ONLY"
    assert direct["json"]["post_info"]["title"] == "Chú thích #hai"
    assert [r["url"] for r in kq["yeu_cau"]].index(dang.TT_CREATOR) < [r["url"] for r in kq["yeu_cau"]].index(dang.TT_DIRECT_INIT)
    print("PASS: scheduled YouTube stays private until publishAt; TikTok direct post asks creator_info first, SELF_ONLY")


def test_tiktok_chunks():
    assert dang.tt_chia(3_000_000) == (3_000_000, 1)
    assert dang.tt_chia(64 * 1024 * 1024) == (64 * 1024 * 1024, 1)
    size = 100 * 1024 * 1024 + 123
    cs, n = dang.tt_chia(size)
    assert cs == 10 * 1024 * 1024 and n == 10                             # remainder rides in the last chunk
    m = Kich([(dang.TT_TOKEN_URL, 200, {}, {"access_token": "a", "refresh_token": "r"}),
              (dang.TT_INBOX_INIT, 200, {}, {"data": {"publish_id": "p", "upload_url": "https://up/x"}, "error": {"code": "ok"}})]
             + [("https://up/x", 206, {}, b"")] * 10
             + [(dang.TT_STATUS, 200, {}, {"data": {"status": "SEND_TO_USER_INBOX"}, "error": {"code": "ok"}})])
    kq, moi = dang.dang_tiktok(m, META, None, size, {"client_key": "k", "client_secret": "s"}, {"refresh_token": "r", "scope": "video.upload"}, cho=0)
    puts = [x for x in m.da if x[0] == "PUT"]
    assert len(puts) == 10 and puts[-1][3] == 10 * 1024 * 1024 + 123 and puts[-1][2]["Content-Range"].endswith(f"-{size - 1}/{size}")
    assert kq["trang_thai"] == "SEND_TO_USER_INBOX" and moi is None        # same refresh token: nothing to store
    print("PASS: TikTok chunking (<=64 MB one piece, else 10 MB with remainder in the last)")


def test_youtube_chunks_resume():
    size = dang.YT_CHUNK + 500
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(b"\0" * size)
    m = Kich([(dang.YT_TOKEN_URL, 200, {}, {"access_token": "a"}),
              (dang.YT_UPLOAD_URL, 200, {"location": "https://up/s"}, b""),
              ("https://up/s", 308, {"range": f"bytes=0-{dang.YT_CHUNK - 1}"}, b""),
              ("https://up/s", 201, {}, {"id": "vid1", "status": {"privacyStatus": "private", "uploadStatus": "uploaded"}})])
    meta = dict(META, youtube=dict(META["youtube"], privacy="public"))
    kq = dang.dang_youtube(m, meta, f.name, size, {"refresh_token": "r", "client_id": "c", "client_secret": "s"})
    os.unlink(f.name)
    puts = [x for x in m.da if x[0] == "PUT"]
    assert puts[1][2]["Content-Range"] == f"bytes {dang.YT_CHUNK}-{size - 1}/{size}"
    assert kq["video_id"] == "vid1" and kq["privacy"] == "private"
    assert any("kiểm duyệt" in x for x in kq["canh_bao"])                  # asked public, got private: unverified project
    print("PASS: YouTube resumable upload continues after 308 and warns when an unaudited project locks it private")


def test_errors():
    tok = {"refresh_token": "r", "client_id": "c", "client_secret": "s"}
    cases = [
        ([(dang.YT_TOKEN_URL, 400, {}, {"error": "invalid_grant"})], "hết hạn"),
        ([(dang.YT_TOKEN_URL, 200, {}, {"access_token": "a"}),
          (dang.YT_UPLOAD_URL, 403, {}, {"error": {"errors": [{"reason": "quotaExceeded"}], "message": "q"}})], "hạn mức"),
        ([(dang.YT_TOKEN_URL, 200, {}, {"access_token": "a"}),
          (dang.YT_UPLOAD_URL, 400, {}, {"error": {"errors": [{"reason": "uploadLimitExceeded"}]}})], "quá số video"),
    ]
    for tra, chu in cases:
        try:
            dang.dang_youtube(Kich(tra), META, None, 10, tok)
            raise AssertionError("no error")
        except dang.LoiDang as e:
            assert chu in str(e), str(e)
    sec, ttok = {"client_key": "k", "client_secret": "s"}, {"refresh_token": "r", "scope": "video.upload,video.publish"}
    direct = dict(META, tiktok={"caption": "x", "che_do": "dang"})
    for tra, chu in [
        ([(dang.TT_TOKEN_URL, 400, {}, {"error": "invalid_grant", "error_description": "x"})], "Đăng nhập TikTok lại"),
        ([(dang.TT_TOKEN_URL, 200, {}, {"access_token": "a", "refresh_token": "r"}),
          (dang.TT_CREATOR, 200, {}, {"data": {"privacy_level_options": ["SELF_ONLY"]}, "error": {"code": "ok"}}),
          (dang.TT_DIRECT_INIT, 403, {}, {"error": {"code": "unaudited_client_can_only_post_to_private_accounts"}})], "chưa qua kiểm duyệt"),
        ([(dang.TT_TOKEN_URL, 200, {}, {"access_token": "a", "refresh_token": "r"}),
          (dang.TT_CREATOR, 200, {}, {"data": {"privacy_level_options": ["SELF_ONLY"]}, "error": {"code": "ok"}}),
          (dang.TT_DIRECT_INIT, 429, {}, {"error": {"code": "spam_risk_too_many_posts"}})], "quá nhiều"),
    ]:
        try:
            dang.dang_tiktok(Kich(tra), direct, None, 10, sec, ttok, cho=0)
            raise AssertionError("no error")
        except dang.LoiDang as e:
            assert chu in str(e), str(e)
    # the current token only has video.upload: direct post is refused before any request
    try:
        dang.dang_tiktok(Kich([]), direct, None, 10, sec, {"refresh_token": "r", "scope": "user.info.basic,video.upload"}, cho=0)
        raise AssertionError("no error")
    except dang.LoiDang as e:
        assert "video.publish" in str(e)
    # a rotated refresh token is handed back so the workflow can store it
    m = Kich([(dang.TT_TOKEN_URL, 200, {}, {"access_token": "a", "refresh_token": "r2"}),
              (dang.TT_INBOX_INIT, 200, {}, {"data": {"publish_id": "p", "upload_url": "https://up/x"}, "error": {"code": "ok"}}),
              ("https://up/x", 201, {}, b""),
              (dang.TT_STATUS, 200, {}, {"data": {"status": "FAILED", "fail_reason": "file_format_check_failed"}, "error": {"code": "ok"}})])
    giu = {}
    try:
        dang.dang_tiktok(m, META, None, 10, sec, ttok, cho=0, giu=giu)
        raise AssertionError("no error")
    except dang.LoiDang as e:
        assert "file_format_check_failed" in str(e)
    assert giu["tok"]["refresh_token"] == "r2"                             # kept even though processing failed
    # one platform failing does not stop the other
    os.environ["YT_TOKEN"] = "không phải json"
    os.environ.pop("TIKTOK_SECRET", None)
    os.environ.pop("TIKTOK_TOKEN", None)
    kq = dang.chay(META, None, 10, Kich([]), False)
    assert not kq["youtube"]["ok"] and "JSON" in kq["youtube"]["loi"]
    assert not kq["tiktok"]["ok"] and "TIKTOK_SECRET" in kq["tiktok"]["loi"]
    os.environ.pop("YT_TOKEN")
    print("PASS: quota, expired token, unaudited TikTok app, spam limit, missing scope and failed processing read in Vietnamese")


def test_cli_dry_run():
    with tempfile.TemporaryDirectory() as d:
        meta, out = os.path.join(d, "m.json"), os.path.join(d, "o.json")
        json.dump(META, open(meta, "w", encoding="utf-8"), ensure_ascii=False)
        env = {k: v for k, v in os.environ.items() if k not in ("YT_TOKEN", "TIKTOK_SECRET", "TIKTOK_TOKEN")}
        env["PYTHONIOENCODING"] = "utf-8"
        subprocess.run([sys.executable, os.path.join(HERE, "..", "anime", "dang.py"), "--meta", meta, "--size", "5000", "--out", out, "--thu"],
                       check=True, env=env, capture_output=True)
        kq = json.load(open(out, encoding="utf-8"))
        assert kq["thu"] and kq["youtube"]["ok"] and kq["tiktok"]["ok"] and len(kq["yeu_cau"]) >= 6
    print("PASS: command line --thu writes the planned requests")


if __name__ == "__main__":
    test_dry_run()
    test_scheduled_and_direct_post()
    test_tiktok_chunks()
    test_youtube_chunks_resume()
    test_errors()
    test_cli_dry_run()
