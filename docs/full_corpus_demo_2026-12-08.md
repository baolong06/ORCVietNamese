# Sáu mô hình Kaggle trên web demo

Nguồn triển khai: `session-output-031/state.zip` của kernel
`bolong0916/ocr-six-parallel-t4`. Mỗi mô hình hoàn tất 5 epoch ảnh từ và 60 epoch
joint dòng/đoạn. Checkpoint được chọn bằng macro CER validation; test riêng sau
khi chọn checkpoint. Không dùng LLM hậu xử lý để tính điểm.

| Mô hình | Joint epoch được chọn | Macro CER test |
| --- | ---: | ---: |
| CNN–BiLSTM–CTC (mặc định) | 28 | 12,8234% |
| CNN–BiGRU–CTC | 55 | 12,8898% |
| ContextHTR | 9 | 13,4449% |
| CNN–TCN–CTC | 55 | 14,8166% |
| HTR–ConvText | 52 | 14,8405% |
| CNN–Transformer–CTC | 25 | 15,5866% |

## Nhập checkpoint

```powershell
python training/deploy_full_corpus.py --archive C:/OCR/state.zip --destination models/full-corpus-20261208
```

Script không ghi đè bộ đã triển khai. Nó kiểm tra SHA-256 của từng checkpoint,
kết quả test, manifest và source frozen trong output với mã nguồn local trước khi
nhập. Chỉ lấy trọng số tốt nhất và các JSON cần để nhận dạng/đối chiếu; optimizer
và trạng thái tiếp tục train vẫn nằm trong archive gốc.

Trong `viz/backend/.env`, đặt:

```dotenv
OCR_BASELINE_SUITE=models/full-corpus-20261208
HTR_PYTHON=C:/OCR/ocr-train-env/Scripts/python.exe
```

`HTR_PYTHON` phải trỏ tới interpreter có Paddle GPU. Các checkpoint mới thay thế
checkpoint epoch 58 trong danh sách demo khi được xác minh đầy đủ. Bộ cũ được giữ
nguyên trên đĩa. Thư mục bộ mới được Git bỏ qua; chưa công bố trọng số lên remote.

## Nhận dạng và bảng điểm

Mọi mô hình nhận ảnh từ/dòng/đoạn theo cùng pipeline lúc train. Ảnh đoạn được tách
dải chữ bằng ảnh rồi ghép logits CTC. Không dùng nhãn tham chiếu để resize hoặc
tách dòng. `/api/comparison` lấy trực tiếp điểm trong bộ triển khai, gồm CER/WER
của từng mức và macro CER; không dùng số liệu lịch sử CRNN/SVTR cho bộ mới.

OCR thuần là mặc định. CNN–BiLSTM giữ tùy chọn LLM hỗ trợ ảnh từ/dòng, chỉ gửi văn
bản OCR, ứng viên CTC và ngữ cảnh train; ảnh/preview không gửi đến API. Điểm test
và bản OCR gốc không bị thay bởi tùy chọn này. Năm mô hình còn lại chạy OCR thuần.
Riêng HTR–ConvText có mục tiêu ngữ cảnh lúc huấn luyện nhưng không cần LLM khi
nhận dạng. Không suy ra cải thiện nhân quả của ngữ cảnh chỉ từ một lần chạy.
