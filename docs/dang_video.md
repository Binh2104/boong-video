# Tự đăng phim lên YouTube và TikTok

Phim dựng xong ở trang **/anime** có nút **Đăng**. Bấm vào, máy soạn sẵn tiêu đề, mô tả, hashtag và chú thích TikTok từ kịch bản, anh sửa rồi bấm **Đăng** (hoặc **Chạy thử**: máy chỉ dựng yêu cầu cho anh xem, không gửi gì). Việc đăng chạy trên GitHub Actions (`.github/workflows/dang.yml`, `anime/dang.py`). Token nằm trong **GitHub Secrets**, không bao giờ nằm trong kho mã.

Mặc định an toàn: YouTube để **Riêng tư**, TikTok vào **hộp nháp**. Muốn đăng công khai thì anh chọn "Công khai" và bấm xác nhận.

## Máy tự soạn chữ thế nào

- **Tiêu đề YouTube**: hai dòng `KHUNG` ghép lại (ví dụ "Tôi ngừng được thời gian… nhưng chỉ 5 giây"), không có `KHUNG` thì lấy `TÊN`. Tối đa 100 ký tự. Phim dọc dưới 3 phút được thêm `#Shorts`.
- **Mô tả**: dòng `YOUTUBE:` hoặc `FACEBOOK:` trong `BÀI ĐĂNG`, không có thì lấy hai câu kể đầu. Cuối mô tả là câu hỏi ở dòng `KẾT` để kéo bình luận, rồi hashtag.
- **Hashtag**: hashtag trong `BÀI ĐĂNG` trước, rồi theo chủ đề (thế giới khối, siêu năng lực, du học, cổ tích…).
- **Chú thích TikTok**: dòng `TIKTOK:` trong `BÀI ĐĂNG` + câu hỏi `KẾT` + hashtag, tối đa 2200 ký tự.
- Phim **ngang** lên YouTube thành video thường. Phim dọc **quá 3 phút** cũng thành video thường, máy báo trước.

## Những việc chỉ anh làm được

Em không đăng nhập, không bấm đồng ý, không đọc hay chép token giúp anh. Anh làm các bước sau một lần.

### 1. Cho GitHub giữ token (GitHub Secrets)

Mở kho trên GitHub → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**. Mỗi secret: đặt tên, rồi dán **nguyên nội dung** file JSON.

| Tên secret | Dán nội dung file |
|---|---|
| `YT_TOKEN_BOONG` | `d:\Boong-Studio\youtube\publish\token-manage.json` (kênh Boong Kể Chuyện) |
| `YT_TOKEN_AHTHIRATHE` | `d:\Boong-Studio\youtube\publish\token-ahthirathe.json` (kênh AH THÌ RA THẾ) |
| `TIKTOK_SECRET` | `d:\Boong-Studio\tiktok\publish\tiktok_secret.json` |
| `TIKTOK_TOKEN` | `d:\Boong-Studio\tiktok\publish\tiktok_token.json` |

Chép nội dung file vào bộ nhớ tạm để dán (ví dụ file của kênh Boong):

```powershell
Get-Content d:\Boong-Studio\youtube\publish\token-manage.json -Raw | Set-Clipboard
```

File token YouTube đã chứa sẵn client_id và client_secret, nên không cần đưa `client_secret.json` lên.

### 2. YouTube: kiểm tra dự án Google Cloud

1. Vào [Google Cloud Console](https://console.cloud.google.com/) → dự án đang dùng cho `client_secret.json` → **Google Auth Platform** → **Audience** (màn hình đồng ý OAuth).
2. Nếu đang ở **Testing**: token chỉ sống **7 ngày**. Bấm **Publish app** để chuyển sang **In production**. Google hiện cảnh báo "ứng dụng chưa xác minh" khi đăng nhập, anh tự dùng thì vẫn đăng nhập được.
3. **Chế độ công khai**: dự án YouTube API chưa qua kiểm duyệt (audit) thì YouTube khoá mọi video đăng qua API ở chế độ Riêng tư. Nếu trước giờ anh đăng bằng `upload-youtube.py` rồi vào Studio mở công khai được thì không sao. Nếu không, gửi đơn [YouTube API Services Audit](https://support.google.com/youtube/contact/yt_api_form). Máy sẽ báo khi gặp trường hợp này.
4. **Hạn mức**: mỗi dự án có 10.000 đơn vị mỗi ngày, đăng một video tốn nhiều đơn vị nên mỗi ngày chỉ đăng được vài video. Hết hạn mức thì máy báo, hạn mức đặt lại khoảng 14 đến 15 giờ chiều giờ Việt Nam.

Thêm kênh khác (ví dụ NB02 LAB đã có `token-nb02lab.json`): tạo secret `YT_TOKEN_NB02LAB`, rồi nhắn Claude thêm kênh đó vào danh sách `KENH_YT` trong `web/src/worker.js`.

### 3. TikTok: app và quyền

- Token hiện có quyền `video.upload`: máy **đẩy video vào hộp nháp** (Hộp thư) trên app TikTok. Anh mở app, dán chú thích (nút **Chép chú thích** trong khung Đăng), chọn chế độ rồi đăng. Hộp nháp không nhận chú thích từ máy, đó là giới hạn của TikTok.
- **Đăng thẳng** (chọn "Đăng thẳng, Chỉ mình tôi") cần thêm quyền `video.publish`:
  1. Vào [TikTok for Developers](https://developers.tiktok.com/) → app của anh → bật **Content Posting API**, bật **Direct Post**, thêm scope `video.publish`.
  2. Đăng nhập TikTok lại với scope mới: trong `upload-tiktok.py` sửa `SCOPE = "video.upload,video.publish"`, xoá `tiktok_token.json`, chạy script một lần, đồng ý trên trang TikTok.
  3. Dán lại `tiktok_token.json` mới vào secret `TIKTOK_TOKEN`.
- **App chưa kiểm duyệt (unaudited)**: đăng thẳng chỉ được ở chế độ **Chỉ mình tôi**, và tài khoản TikTok phải để riêng tư. Muốn máy đăng công khai thì gửi app đi kiểm duyệt trong trang TikTok for Developers (TikTok yêu cầu trang đăng theo đúng hướng dẫn giao diện của họ, lúc đó nhắn Claude chỉnh theo).
- TikTok có thể cấp refresh token mới sau mỗi lần làm mới. Máy tự lưu lại vào secret `TIKTOK_TOKEN` bằng `GH_PAT`, nên `GH_PAT` cần quyền **Secrets: Read and write** (token loại fine-grained) hoặc quyền `repo` (token loại classic). Không có quyền này thì máy báo, anh dán lại token bằng tay.
- Nếu anh vẫn chạy `upload-tiktok.py` trên máy, script đó có thể làm mới token ở máy, và token trên GitHub có thể hết dùng được. Khi máy báo "Đăng nhập TikTok lại", dán lại `tiktok_token.json` mới nhất vào secret.
- Kênh AH THÌ RA THẾ hiện chưa có token TikTok riêng, nên TikTok chỉ đăng được lên một tài khoản. Khi có token thứ hai, nhắn Claude mở rộng.

### 4. (Không bắt buộc) Hiện "đã kết nối" trên trang

Trang đọc tên các secret (không đọc giá trị) để biết kênh nào đã kết nối. Việc này cần `GH_TOKEN` của trang web có quyền **Secrets: Read**. Thiếu quyền thì trang vẫn đăng bình thường, chỉ không hiện chữ "(chưa kết nối)".

## Dùng hằng ngày

- **Đăng một phim**: bước 4 (Phim của bạn) → **Đăng** → sửa chữ → **Chạy thử** nếu muốn xem trước yêu cầu → **Đăng**. Kết quả và đường link hiện ngay dưới phim.
- **Tự đăng khi dựng xong**: bước 3 → mở **Tự đăng khi dựng xong** → bật, chọn YouTube / TikTok và kênh. Tự đăng luôn để YouTube Riêng tư và TikTok vào nháp.
- **Hẹn giờ** (YouTube): chọn Hiển thị **Công khai** và giờ trong ô **Hẹn giờ đăng**, bấm xác nhận. Video để Riêng tư tới giờ đó rồi YouTube tự công khai. Hẹn giờ mà không chọn Công khai thì máy không nhận.
- Các lỗi hay gặp (hết hạn mức, token hết hạn, app TikTok chưa kiểm duyệt, đăng quá nhiều) đều hiện bằng tiếng Việt kèm cách xử lý. Chi tiết từng lần chạy ở mục **Actions** trên GitHub, workflow **Dang video**.

## Kiểm tra (không gửi gì lên mạng)

```powershell
node tests/dang_bai.cjs
```

```powershell
python tests/dang_thu.py
```
