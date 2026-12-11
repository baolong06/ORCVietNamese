# UIT-HWDB: dữ liệu kèm branch BaoLong

Toàn bộ ba thư mục dataset local được lưu trong `archives/` dưới dạng ZIP trên
**Git LFS**: ảnh, nhãn hiện tại, bản nhãn gốc được giữ lại và các file audit.
Giải nén xong có cùng cấu trúc đường dẫn mà các script train sử dụng.

## Tải và giải nén

Cài [Git LFS](https://git-lfs.com/) trên máy trước, sau đó chạy từ thư mục gốc repo:

```powershell
git lfs install
git lfs pull --include="dataset/archives/*.zip"
python training/dataset_archives.py extract
```

Nếu mới tải repo:

```powershell
git clone --branch BaoLong https://github.com/baolong06/ORCVietNamese.git
cd ORCVietNamese
git lfs install
git lfs pull --include="dataset/archives/*.zip"
python training/dataset_archives.py extract
```

Python chỉ dùng thư viện chuẩn để giải nén. Công cụ kiểm tra SHA-256 của archive
và từng file trong lúc giải nén, từ chối ghi đè thư mục dataset đã tồn tại.
Muốn giải nén sang nơi khác:

```powershell
python training/dataset_archives.py extract --output D:/OCR/dataset
```

Kiểm tra toàn bộ archive mà không giải nén:

```powershell
python training/dataset_archives.py verify
```

Nếu ZIP chỉ chứa vài dòng bắt đầu bằng `version https://git-lfs.github.com/spec/v1`,
máy mới chỉ nhận LFS pointer; chạy `git lfs pull` để tải dữ liệu thực. Việc tải
ZIP source thông thường của GitHub có thể chỉ chứa pointer, tùy cấu hình repo.

## Cấu trúc sau giải nén

```text
dataset/
├── UIT_HWDB_line/
│   ├── UIT_HWDB_line/{train_data,test_data}/<document>/
│   └── audit_2026-11-02/
├── UIT_HWDB_word/
│   ├── UIT_HWDB_word/{train_data,test_data}/<document>/
│   └── audit_2026-11-02/
└── UIT_HWDB_paragraph/
    ├── UIT_HWDB_paragraph/{train_data,test_data}/<document>/
    └── audit_2026-11-02/
```

`manifest.json` ghi số file, số ảnh, dung lượng và SHA-256 của ba ZIP. Mỗi ZIP
có thêm `__snapshot__/manifest.json` để đối chiếu SHA-256 từng file; file kiểm kê
này chỉ phục vụ snapshot, không phải một nhãn train. Các thư mục giải nén được
Git bỏ qua để tránh commit trùng nội dung archive.

## Nguồn và giới hạn

- Nguồn dữ liệu: [UIT-HWDB dataset](https://github.com/hieunghia-pat/UIT-HWDB-dataset).
- Bài báo: [UIT-HWDB, Nguyen, Vo và Nguyen, RIVF 2022](https://arxiv.org/abs/2211.05407).
- Snapshot là bản dữ liệu local dùng cho nghiên cứu trong project. Giữ nguyên
  attribution và tuân theo điều kiện sử dụng của nguồn gốc.
- Word, line và paragraph là các cách cắt từ cùng nguồn tài liệu. Phải chia tập
  theo nguồn khi kết hợp chúng để tránh rò rỉ dữ liệu.
- File audit và nhãn gốc được lưu để truy vết, không có nghĩa mọi bản chép đã
  được kiểm tra thị giác đầy đủ. Một số vấn đề nhãn đã được ghi trong `docs/`.
- Script tạo archive không sửa ảnh hoặc nhãn và không đưa API key, checkpoint
  model hay môi trường Python vào dataset.
