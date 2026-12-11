# Checkpoint OCR đang dùng trên web

Residual CNN–BiLSTM–visual-attention–CTC, được train từ đầu trên UIT-HWDB:
5 epoch ảnh từ và 60 epoch ảnh dòng, chọn checkpoint ở epoch dòng 58 bằng CER
validation. Toàn bộ số liệu dưới đây dùng greedy CTC, không có LLM.

| Tập | Số ảnh dòng | CER | WER | Đúng toàn dòng |
| --- | ---: | ---: | ---: | ---: |
| Validation | 574 | 4,7743% | 15,5269% | 100/574 |
| Test gốc | 201 | 7,6477% | 22,1557% | 32/201 |

Đây là kết quả của snapshot và quy trình đánh giá trong project. Validation
được dùng lặp lại để phát triển; test gốc cũng đã được báo cáo trong các
thực nghiệm trước. Không coi đây là điểm trên một corpus độc lập mới.

`best.pdparams` được lưu qua Git LFS. `provenance.json` chứa kiến trúc,
alphabet và kích thước ảnh; không thay dictionary của model cũ vào model này.

SHA-256 checkpoint:

```text
8e5bb02604a838fb8d9b09103e4eb1e854ef8759f70a2d6f697435b89cbefb2b
```

Tải trọng số sau khi clone branch `BaoLong`:

```powershell
git lfs install
git lfs pull --include="models/context-htr-epoch58/best.pdparams"
```

Backend dùng `HTR_RUN_DIR` và `HTR_PYTHON`; interpreter OCR cần Paddle GPU.
Các giá trị mặc định và ví dụ nằm ở `viz/backend/.env.example`. Pipeline OCR
không nhận nhãn tham chiếu và không dùng LLM. Web có thể gọi LLM ở bước sau để
đối chiếu ảnh với bản OCR theo cấu hình riêng.
