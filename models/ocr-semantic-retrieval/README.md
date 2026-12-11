# Embedding ngữ cảnh cho bước LLM của web demo

Model: [sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2),
revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`. Bản ONNX quantized chạy
trên CPU, mean pooling có attention mask, chuẩn hóa L2, 384 chiều.

Đây là sentence embedding để so độ gần nghĩa, không phải model OCR hay model
sinh văn bản. Điểm cosine không phải độ tin cậy của bản chép chữ. Model card và
giấy phép Apache 2.0 được giữ trong `encoder/MODEL_CARD.md`, `encoder/LICENSE.txt`.

`index.json` và `vectors.npy` gồm 5.102 đoạn duy nhất lấy từ 5.475 dòng **train**
trong manifest đã chốt; không thêm nhãn validation/test. Hash nguồn:

```text
0de3b726780cf6b6dce41996c543ad3372d853f3f2f4673b09f0c0d2759d2b73
```

Tải các tài nguyên sau khi clone branch BaoLong:

```powershell
git lfs pull --include="models/ocr-semantic-retrieval/**"
```

Web embed bản OCR và các ứng viên đọc từ CTC, tìm ngữ cảnh theo cosine có lọc
trùng từ, rồi đưa **chỉ văn bản và điểm cosine** cho LLM chọn mã ứng viên OCR.
Không gửi ảnh, preview hay đường dẫn ảnh đến API LLM. Ngữ cảnh được ghi rõ chỉ để
tham khảo, không phải đáp án. Các đoạn không đủ gần sẽ không được đưa vào prompt.
Model/ảnh/nhãn của pipeline train OCR không thay đổi bởi bước hậu xử lý này.

LLM chỉ được chọn nguyên ứng viên OCR đã có, không tự viết câu hoặc thay từ
bằng từ đồng nghĩa. Backend tính thêm cosine giữa từng ứng viên và ngữ cảnh
truy hồi. Không có lượt đọc ảnh bằng LLM. Cosine cao không bảo đảm đúng chữ;
nếu OCR không sinh cách đọc đúng, tầng chọn ứng viên không thể sửa lỗi đó.

Tạo index mới từ một manifest train có provenance:

```powershell
python training/build_semantic_index.py `
  --train runs/context-scratch/data/train.tsv `
  --output models/my-new-semantic-index
```

Không ghi đè index hiện tại trong lúc server đang dùng. Đặt
`OCR_SEMANTIC_INDEX` sang thư mục mới và khởi động lại backend. Đặt
`OCR_SEMANTIC_ENABLED=0` nếu chỉ muốn dùng văn bản ứng viên OCR, không embedding.
