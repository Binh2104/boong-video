---
name: boong-ai-video-edit
description: Lập kế hoạch, dựng thử và kiểm tra video Boong bằng hệ thống hiện có của boong-video. Dùng khi cải thiện nhịp dựng, cảnh, chữ, âm thanh hoặc quy trình AI hỗ trợ dựng video.
---

# Boong AI Video Edit — bản dự thảo

## Nguồn và giới hạn

- Bài 1 của Bảo Dạy Edit: https://www.youtube.com/watch?v=yNGzCKubEng — đã đọc phụ đề tự động tiếng Anh; có thể sai thuật ngữ. Nội dung tham khảo: tổ chức tư liệu, cơ bản về lớp/timeline/điểm neo và dùng ví dụ để AI hiểu yêu cầu.
- Năm video còn lại chưa có phụ đề truy cập được. Không coi các bước dưới đây là bản tóm tắt đầy đủ khóa học. Bổ sung sau khi có nội dung từng bài.
- Các quy trình Boong bên dưới là đề xuất áp dụng vào repository, không phải tuyên bố tác giả đã hướng dẫn chính xác như vậy.

## Khi bắt đầu

1. Đọc AGENTS.md và hướng dẫn thực tế trong repository nếu có; kiểm tra README, mã và lệnh hiện hành trước khi sửa. Xác định loại video, thời lượng, tỉ lệ, đối tượng xem, lời thoại, nguồn tư liệu và đầu ra.
2. Xác định máy dựng đang dùng: anime/, ke_chuyen/, tong_tai/ hoặc engine/; web/ và GitHub Actions điều phối theo cấu hình thực tế. Không giả định đã có Blender, After Effects hay Local AI.
3. Kiểm kê nguồn hình, giọng, font, nhạc và quyền sử dụng. Làm việc trong thư mục dự án; không đưa key, giọng cá nhân hay tài liệu riêng tư vào repo công khai.
4. Chọn một ví dụ hoặc cảnh tham chiếu cụ thể, ghi rõ thời điểm, cách dựng và mục tiêu thay đổi. Giữ nguyên bản gốc; thử nghiệm trên bản riêng.

## Quy trình dựng

1. Phân tích kịch bản thành các beat: thời điểm, lời, hành động, bố cục, góc máy, chữ, âm thanh và mục đích kể chuyện. Hook phải phù hợp câu chuyện, không hứa hẹn sai nội dung.
2. Lập storyboard ngắn: mỗi cảnh nêu chủ thể, bối cảnh, chuyển động, điểm nhấn, chuyển cảnh và thời lượng ước tính. Lấy thời lượng lời đọc thực tế để căn hình và phụ đề.
3. Dựng một đoạn thử ngắn ở độ phân giải thấp bằng máy dựng sẵn có. Ưu tiên khả năng đọc được nhân vật, bối cảnh, chữ và hành động; chỉ thêm hiệu ứng khi phục vụ nội dung.
4. Dùng lớp, thứ tự vẽ và điểm neo hợp lý cho chữ, nhân vật và đồ vật. Nếu tạo chuyển động, kiểm tra vị trí bắt đầu/kết thúc, nhịp và sự liên tục. Không khẳng định có tính năng mask hay speed ramp nếu mã hiện tại chưa hỗ trợ.
5. Căn lời, phụ đề và hiệu ứng âm thanh theo hành động; kiểm tra giọng rõ và nhạc không lấn tiếng. Chỉ dùng tài nguyên âm nhạc có quyền sử dụng phù hợp.
6. Xem video thật, ghi lỗi có mốc thời gian, sửa ưu tiên lỗi lớn trước. Sau khi đoạn thử đạt yêu cầu mới mở rộng toàn video và xuất bản dựng cuối.

## Áp dụng vào code

- Anime: kiểm tra anime/may.js, anime/dien_vien.js, anime/vai.js, các tệp canh_*.js và anime/lam_phim.py trước khi chọn điểm sửa. Không sửa anime/hinh_chung.js bằng tay nếu là tệp sinh tự động; kiểm tra quy trình gop_hinh.py.
- Các loại phim khác: kiểm tra mã tương ứng trong ke_chuyen/, tong_tai/ hoặc engine/ cùng phần giao diện web và workflow liên quan.
- Giữ bản xem thử và bản render nhất quán theo kiến trúc thực tế. Thay đổi nhỏ, có thể kiểm chứng; không tự cài công cụ ngoài hoặc giả định các đường dẫn, API và tham số chưa được kiểm tra.
- Làm rõ đầu ra: những gì đã triển khai, lệnh chạy phù hợp, file tạo ra, hạn chế và phần chưa kiểm chứng.

## Kiểm tra nghiệm thu

- Chạy test liên quan sẵn có và một lượt dựng ngắn nếu môi trường đủ điều kiện. Nếu thiếu công cụ, báo cụ thể và không khẳng định render thành công.
- Xem các khung hình đầu, giữa, cuối và những chỗ chuyển cảnh; kiểm tra nhân vật không bị cắt, cảnh không mất và phụ đề dễ đọc trên màn hình dọc.
- Nghe đoạn đầu và các điểm chuyển lời; kiểm tra phụ đề khớp, không im tiếng hoặc lấn tiếng. Ghi nhận lỗi và mốc thời gian.
- Thử lại sau khi sửa, báo kết quả thực tế; không coi việc chương trình chạy xong là bằng chứng video đẹp.

## Cần bổ sung khi có phụ đề

https://www.youtube.com/watch?v=l1WjOBYRTd4
https://www.youtube.com/watch?v=_KbCPbQ1zsA
https://www.youtube.com/watch?v=NwGBKLQAbq4
https://www.youtube.com/watch?v=uPnC26rzdhk
https://www.youtube.com/watch?v=AVac90Ey91o

Đối chiếu từng bài, trích ý bằng lời riêng, phân biệt nội dung của tác giả và quyết định thiết kế của dự án; kiểm tra tính khả thi trước khi mở rộng skill.
