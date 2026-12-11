# Thực nghiệm mã đi tuần

Phần minh họa đi kèm bài trình bày Đồ thị Hamilton và ứng dụng bài toán mã đi tuần.
Python 3.11 trở lên, chỉ cần thư viện chuẩn. Kết quả gốc chạy ngày 09/12/2026
bằng Python 3.12.16 trên CPU Windows.

Chạy lại từ thư mục đã giải nén:

    python knight_tour.py --output results_chay_lai

Kịch bản thử mọi ô xuất phát của bàn 5x5, 6x6, 8x8, tổng cộng 125 ô.
Ba thuật toán: DFS theo hướng cố định, Warnsdorff tham lam, Warnsdorff có quay lui.
Mỗi ca chạy ba lần, thời gian lấy trung vị. Hai bản DFS giới hạn 20.000 nút.
Mọi kết quả tìm thấy đều được kiểm tra bằng valid(). Thứ tự hướng và phá hòa
được ghi trong MOVES. Tour mở là tiêu chí của bộ so sánh. Một tour kín 8x8
được chạy và xác minh riêng, cùng một ca âm tính trên bàn 3x3.

results.json: kết quả đầy đủ, hành trình, thông số máy và trạng thái mỗi ca.
summary.csv: bảng tổng hợp. Hết ngân sách không phải chứng minh vô nghiệm.
Các số thời gian có thể thay đổi khi chạy trên máy khác.

Nguồn lý thuyết và tham chiếu thiết kế nằm trong sources.json. Các bản bài giảng
trên Drive chỉ dùng để tham khảo, không đóng gói lại trong bộ mã này.
