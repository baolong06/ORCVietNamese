# Nhận diện chữ viết tay tiếng Việt

Nghiên cứu và phát triển mô hình OCR chuyển ảnh chữ viết tay tiếng Việt thành văn bản, sử dụng dữ liệu **UIT-HWDB**. Dự án gồm pipeline huấn luyện OCR, các thực nghiệm cải tiến và web demo để tải ảnh, nhận dạng, sao chép kết quả.

## Thành viên nhóm

| Họ và tên | Mã sinh viên |
| --- | --- |
| Lương Bảo Long | 12424022 |
| Lương Trung Chiến | 12424041 |

## Tổng quan đề tài

Chữ viết tay tiếng Việt có nhiều dấu thanh, dấu phụ và các nét dễ nhầm lẫn. Khi ảnh bị thu nhỏ, mất dấu hoặc có nét viết biến dạng, model có thể đọc sai một vài ký tự khiến cả từ và câu thay đổi nghĩa. Đề tài tập trung cải thiện **khả năng nhận dạng trực tiếp từ ảnh**, đồng thời xây dựng quy trình đo lường để phân biệt lỗi dữ liệu, tiền xử lý, huấn luyện và giải mã.

CRNN và SVTR trên PaddleOCR được dùng làm các mô hình tham chiếu. Hướng cải tiến đang triển khai là **residual CNN → BiLSTM → self-attention trên đặc trưng ảnh → CTC**:

- **Residual CNN:** 9 lớp convolution, gồm hai khối residual bổ sung để học đặc trưng nét chữ và dấu.
- **BiLSTM và visual self-attention:** học quan hệ giữa các vị trí trong dòng ảnh, hỗ trợ phân biệt chuỗi ký tự và chữ viết khó đọc.
- **Chuẩn hóa có mask:** loại vùng padding khỏi thống kê chuẩn hóa và attention, giúp kết quả nhất quán khi chạy từng ảnh hoặc theo batch.
- **Huấn luyện từ đầu:** toàn bộ khoảng 3,62 triệu tham số được khởi tạo mới; học trên ảnh từ trước, sau đó học ảnh dòng. Lượt này không nạp checkpoint của các model cũ.
- **Tăng cường ảnh trong train:** xoay, nghiêng và giãn nhẹ với nền trắng mở rộng; không xóa ngẫu nhiên nét chữ. Validation dùng tiền xử lý cố định.
- **Đánh giá OCR độc lập:** chọn checkpoint bằng CER validation, theo dõi thêm WER và tỷ lệ dòng đúng hoàn toàn. Kết quả train được tính từ **greedy CTC, không dùng LLM hay bộ sửa ngôn ngữ bên ngoài**.

Web demo có thêm bước LLM nhận ảnh gốc và bản OCR để đề xuất bản chép phù hợp hơn. Đây là tầng hỗ trợ khi chạy demo; **nó không tham gia train và không được dùng để tính các chỉ số OCR của thực nghiệm**.

### Dữ liệu và cách chia tập

[UIT-HWDB](https://github.com/hieunghia-pat/UIT-HWDB-dataset) gồm ảnh từ, dòng và đoạn văn. Ba phần là các cách cắt từ cùng nguồn tài liệu, nên không được coi là ba corpus độc lập rồi chia ngẫu nhiên riêng rẽ.

Pipeline hiện tại chuẩn hóa nhãn Unicode NFC, kiểm tra ảnh/nhãn và hash ảnh, gom nhóm tài liệu có nội dung gần trùng và giữ ranh giới nguồn giữa ảnh từ và ảnh dòng:

| Phần dữ liệu | Số lượng sử dụng |
| --- | ---: |
| Dòng train | 5.475 |
| Dòng validation | 574 |
| Dòng test gốc được giữ riêng | 201 |
| Dòng train lịch sử loại vì chồng nhóm với test | 1.023 |
| Ảnh từ dùng trong train | 83.614 |

Kiểm tra cấu trúc và hash không có nghĩa toàn bộ nhãn đã được đối chiếu thủ công. Một số nhãn khó cần tiếp tục rà bằng ảnh. Các tham số và checkpoint được chọn bằng validation; tập test không được dùng cho optimizer hoặc dò cấu hình.

Dữ liệu đầy đủ được cung cấp trong branch này qua **Git LFS**, dưới dạng ba ZIP
word, line và paragraph. Sau khi clone repo, tải và giải nén từ thư mục gốc:

```powershell
git lfs install
git lfs pull --include="dataset/archives/*.zip"
python training/dataset_archives.py extract
```

Xem [hướng dẫn dataset](dataset/README.md) và [kiểm kê snapshot](dataset/manifest.json)
để biết checksum, số lượng file và cách kiểm tra. Cấu trúc sau giải nén:

```text
dataset/
├── UIT_HWDB_word/UIT_HWDB_word/{train_data,test_data}/
├── UIT_HWDB_line/UIT_HWDB_line/{train_data,test_data}/
└── UIT_HWDB_paragraph/UIT_HWDB_paragraph/{train_data,test_data}/
```

Trong mỗi thư mục tài liệu có ảnh và `label.json`. Ảnh đoạn văn chưa được đưa vào
model nhận dạng một dòng. Archive dataset được quản lý bằng Git LFS; thư mục
giải nén, checkpoint và môi trường Python được Git bỏ qua.

### Trạng thái các thực nghiệm

- Đã sửa cấu hình ảnh CRNN để khớp checkpoint demo và lỗi mã hóa tiếng Việt ở tiến trình OCR trên Windows.
- Đã sửa lỗi dự đoán thay đổi theo padding/batch trong pipeline HTR mới.
- Lượt fine-tune thêm residual và attention vào checkpoint cũ chưa vượt baseline; lượt tăng cường ảnh giảm lỗi trung bình nhưng không cải thiện mọi chỉ số.
- Kiến trúc cải tiến đang được huấn luyện **từ trọng số ngẫu nhiên**, theo lịch 5 epoch ảnh từ và tối đa 60 epoch ảnh dòng, có dừng sớm. Chưa coi đây là model tốt hơn trước khi có kết quả đánh giá đầy đủ.
- Checkpoint mới không tự động thay vào web. Demo hiện dùng các checkpoint CRNN/SVTR đã cấu hình ở backend.

Chi tiết phương pháp và thực nghiệm nằm trong [training/README.md](training/README.md), [đánh giá bài báo UIT-HWDB](docs/uit_hwdb_paper_followup_2026-11-05.md) và [thiết kế train kiến trúc cải tiến từ đầu](docs/context_from_scratch_2026-11-05.md).

## Cấu trúc dự án

Các thành phần chính trên branch `BaoLong` được tổ chức theo dữ liệu, huấn luyện,
nghiên cứu và demo:

```text
ORCVietNamese/
├── README.md                            # Tổng quan, cài đặt và cách sử dụng
├── .gitattributes                       # Quy tắc Git LFS cho archive dataset
├── .gitignore                           # Bỏ qua key, dữ liệu giải nén và checkpoint
│
├── dataset/                             # Snapshot UIT-HWDB trên Git LFS
│   ├── README.md                        # Hướng dẫn tải, kiểm tra và giải nén
│   ├── manifest.json                    # Số lượng file, dung lượng và SHA-256
│   └── archives/
│       ├── UIT_HWDB_word.zip            # 110.745 ảnh từ cùng nhãn và audit
│       ├── UIT_HWDB_line.zip            # 7.273 ảnh dòng cùng nhãn và audit
│       └── UIT_HWDB_paragraph.zip       # 1.144 ảnh đoạn cùng nhãn và audit
│
├── training/                            # Pipeline OCR; không gọi API LLM
│   ├── README.md                        # Phương pháp và các thực nghiệm
│   ├── requirements.txt                 # Thư viện cho chuẩn bị dữ liệu và train
│   ├── dataset_archives.py              # Đóng gói, kiểm tra, giải nén dataset
│   ├── prepare_manifests.py             # Chia ảnh dòng theo nhóm tài liệu nguồn
│   ├── prepare_htr.py                   # Chia ảnh từ cùng ranh giới và tạo alphabet
│   ├── train_htr.py                     # CNN–BiLSTM–CTC và tiện ích train chung
│   ├── context_htr.py                   # Residual CNN–BiLSTM–attention–CTC
│   ├── htr_augmentation.py              # Tăng cường ảnh trong quá trình train
│   ├── train_context_scratch.py         # Train toàn bộ kiến trúc cải tiến từ đầu
│   ├── eval_htr.py                      # Đánh giá checkpoint bằng greedy CTC
│   ├── infer_htr.py                     # Nhận dạng ảnh không cần nhãn tham chiếu
│   ├── analyze_htr_errors.py            # Phân tích lỗi và so sánh dự đoán
│   ├── report_scratch_training.py       # Tổng hợp tiến độ và chỉ số từng epoch
│   └── watch_scratch_training.py        # Theo dõi run và cập nhật báo cáo local
│
├── docs/                                # Bài báo, chẩn đoán và thiết kế thí nghiệm
│   ├── ocr_training_diagnosis_2026-11-04.md
│   ├── uit_hwdb_paper_followup_2026-11-05.md
│   ├── context_ocr_experiment_2026-11-05.md
│   └── context_from_scratch_2026-11-05.md
│
├── viz/                                 # Web demo nhận dạng chữ viết tay
│   ├── backend/
│   │   ├── server.py                    # FastAPI + Gradio, phục vụ API và giao diện
│   │   ├── inference.py                 # Tiền xử lý và gọi checkpoint CRNN/SVTR
│   │   ├── beam_infer.py                # Suy luận SVTR với decoder beam
│   │   ├── ctc_beam.py                  # Thuật toán giải mã CTC beam
│   │   ├── decoder_lm.json              # Thống kê ngôn ngữ cho decoder demo
│   │   ├── llm_correction.py            # LLM đối chiếu ảnh sau OCR khi chạy demo
│   │   ├── .env.example                 # Mẫu đường dẫn model và cấu hình API LLM
│   │   └── requirements.txt             # Thư viện backend
│   └── frontend/
│       ├── package.json                 # Thư viện và lệnh build giao diện
│       └── src/
│           ├── App.tsx                  # Trang demo chính
│           ├── components/              # Upload ảnh, chọn model và hiện kết quả
│           ├── hooks/                   # Trạng thái gọi API nhận dạng
│           └── lib/                     # Gradio client và tiện ích giao diện
│
├── rec_svtr_stage2.yml                   # Cấu hình checkpoint SVTR của demo
├── rec_crnn_stage2.yml                   # Cấu hình checkpoint CRNN của demo
├── vietnamses_dict.txt                   # Dictionary tương thích checkpoint demo
├── CRNN/                                # Cấu hình, log và hình phân tích CRNN cũ
├── SVTR/                                # Cấu hình, log và hình phân tích SVTR cũ
├── crnn-uit-handwritten.ipynb            # Notebook huấn luyện CRNN tham chiếu
├── svtr-uit-handwitten.ipynb              # Notebook huấn luyện SVTR tham chiếu
├── demo-viz-ui.ipynb                     # Notebook demo web tham chiếu
├── demo-streamlit-ui.ipynb               # Notebook demo Streamlit tham chiếu
└── app.py                               # Ứng dụng Streamlit tham chiếu
```

Sau khi giải nén, ba thư mục `dataset/UIT_HWDB_word/`, `dataset/UIT_HWDB_line/`
và `dataset/UIT_HWDB_paragraph/` xuất hiện tại máy local. File `viz/backend/.env`
được tạo từ `.env.example` để chứa cấu hình và API key riêng. Khi làm theo lệnh
train bên dưới, `runs/` chứa manifest, alphabet, checkpoint, dự đoán và báo cáo.
Các thư mục sinh ra này cùng môi trường `.venv/` được Git bỏ qua.

Các bài kiểm tra nằm trong những file `test_*.py` ở `training/` và
`viz/backend/`. `training/` cũng giữ các script train/fine-tune và báo cáo của
những thực nghiệm trước để đối chiếu; sơ đồ trên ưu tiên pipeline cải tiến
hiện tại. LLM và decoder ngôn ngữ của web demo không tham gia pipeline train này.

## Chạy demo trên máy cá nhân

Các lệnh dưới đây dùng **PowerShell trên Windows**, chạy từ thư mục gốc của repo. Môi trường đã kiểm tra trong quá trình phát triển là Python 3.11, PaddlePaddle GPU 3.2.2, mã nguồn PaddleOCR `release/2.7` và RTX 2070 Super 8 GB. Cần Node.js để build giao diện và driver/CUDA phù hợp với wheel Paddle GPU.

### 1. Tải mã nguồn và tạo môi trường

```powershell
git clone --branch BaoLong https://github.com/baolong06/ORCVietNamese.git
cd ORCVietNamese

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip

git clone --branch release/2.7 --depth 1 https://github.com/PaddlePaddle/PaddleOCR.git ..\PaddleOCR
```

Cài **PaddlePaddle GPU tương thích driver/CUDA và hệ điều hành** theo [hướng dẫn chính thức](https://www.paddlepaddle.org.cn/install/quick). Phiên bản GPU 3.2.2 đã được dùng để kiểm tra pipeline train của dự án. Sau khi cài Paddle:

```powershell
python -m pip install -r ..\PaddleOCR\requirements.txt
python -m pip install -r viz/backend/requirements.txt
python -m pip install -r training/requirements.txt
python -c "import paddle; print(paddle.__version__); print('CUDA:', paddle.is_compiled_with_cuda())"
```

Huấn luyện và decoder SVTR beam hiện tại cần bản Paddle hỗ trợ GPU. Nếu dùng CPU cho demo, phải chọn decoder greedy và chỉnh `Global.use_gpu` trong cấu hình inference; CPU không phải cấu hình train của hướng dẫn này.

### 2. Tải checkpoint tham chiếu cho demo

- [SVTR Stage 2 trên Kaggle Models](https://www.kaggle.com/models/thoandanh/svtr-vietnamese-handwriten).
- [CRNN Stage 2 trên Kaggle Models](https://www.kaggle.com/models/thoandanh/crnn-vietnamese-handwriten).

Tải và giải nén model; các đường dẫn `SVTR_CKPT` và `CRNN_CKPT` trỏ tới prefix checkpoint **không có đuôi `.pdparams`**. Ví dụ SVTR kết thúc bằng `SVTR/Stage2/best_accuracy/best_accuracy`, CRNN kết thúc bằng `CRNN/Stage2/best_accuracy`.

Dictionary của checkpoint demo có 161 dòng; sau khi Paddle thêm space và blank, head có 163 đầu ra. Giữ nguyên mapping này khi dùng trọng số cũ. Model train từ đầu dùng alphabet riêng được lưu trong provenance của run.

### 3. Cấu hình đường dẫn và API key LLM

Tạo file cấu hình backend:

```powershell
Copy-Item viz/backend/.env.example viz/backend/.env
```

Mở `viz/backend/.env`, thay các đường dẫn ví dụ bằng đường dẫn thật trên máy. Có thể dùng dấu `/` cho đường dẫn Windows:

```dotenv
PADDLEOCR_DIR=C:/OCR/PaddleOCR
PADDLEOCR_PYTHON=C:/OCR/ORCVietNamese/.venv/Scripts/python.exe
WORK_DIR=C:/OCR/ORCVietNamese
DICT_PATH=C:/OCR/ORCVietNamese/vietnamses_dict.txt
SVTR_CFG=C:/OCR/ORCVietNamese/rec_svtr_stage2.yml
CRNN_CFG=C:/OCR/ORCVietNamese/rec_crnn_stage2.yml
SVTR_CKPT=C:/OCR/models/SVTR/Stage2/best_accuracy/best_accuracy
CRNN_CKPT=C:/OCR/models/CRNN/Stage2/best_accuracy
TEMP_DIR=C:/OCR/ORCVietNamese/temp_infer
SVTR_DECODER=beam
VIZ_HOST=127.0.0.1
VIZ_PORT=7860
GRADIO_SHARE=0

# ModelAPI.vn hoặc nhà cung cấp tương thích OpenAI có model đọc ảnh
OCR_LLM_PROVIDER=openai
OCR_LLM_BASE_URL=https://api.modelapi.vn/v1
OCR_LLM_MODEL=<ID model có khả năng đọc ảnh trong tài khoản>
OCR_LLM_API_KEY=<API key của bạn>
OCR_LLM_TIMEOUT=45
```

Với nhà cung cấp khác tương thích OpenAI, thay `OCR_LLM_BASE_URL` bằng URL gốc của dịch vụ, thường kết thúc bằng `/v1`, và chọn đúng model hỗ trợ đầu vào ảnh. Để dùng Anthropic, thay bốn biến sau:

```dotenv
OCR_LLM_PROVIDER=anthropic
OCR_LLM_BASE_URL=https://api.anthropic.com
OCR_LLM_MODEL=<ID model Claude hỗ trợ đọc ảnh>
OCR_LLM_API_KEY=<Anthropic API key>
```

Backend cũng nhận các biến `OPENAI_MODEL`, `OPENAI_BASE_URL`, `OPENAI_API_KEY` hoặc `ANTHROPIC_MODEL`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_API_KEY`/`ANTHROPIC_AUTH_TOKEN`; biến `OCR_LLM_*` có ưu tiên cao hơn. Biến môi trường của tiến trình có ưu tiên hơn file `.env`. Khởi động lại backend sau khi đổi cấu hình.

**API key chỉ đặt ở backend.** File `.env` được Git bỏ qua; không đưa key vào README, commit hoặc biến frontend `VITE_*`.

Khi nhận dạng trên web, ảnh gốc và bản OCR được gửi tới API đã cấu hình. Giao diện chỉ hiện một kết quả cuối cùng và nút sao chép. Nếu thiếu key, API hết hạn mức, timeout hoặc trả bản sửa không hợp lệ, ứng dụng giữ kết quả OCR. Giới hạn mức thay đổi và prompt bảo thủ không bảo đảm LLM luôn chép đúng ảnh. Chưa có đánh giá toàn tập chứng minh mức cải thiện chung của tầng LLM.

### 4. Build giao diện và chạy demo

```powershell
Push-Location viz/frontend
npm ci
npm run build
Pop-Location

python viz/backend/server.py
```

Mở [http://127.0.0.1:7860/#demo](http://127.0.0.1:7860/#demo), tải ảnh **một dòng chữ** và chọn SVTR hoặc CRNN. `/healthz` trả trạng thái server và việc cấu hình LLM mà không trả API key; `/api/models` liệt kê model demo.

Để phát triển frontend riêng, chạy `npm run dev` trong `viz/frontend` và giữ backend chạy ở cổng 7860. Với ảnh cắt dòng UIT-HWDB, nên giữ `Adaptive thresholding` tắt: đối chứng đã cho thấy bước này có thể làm hỏng nét ở một số ảnh.

## Huấn luyện kiến trúc cải tiến trên GPU

Tải archive bằng `git lfs pull` và giải nén dataset như hướng dẫn ở trên. Các lệnh dưới đây tạo một thư mục run mới trong `runs/`, không dùng API LLM:

```powershell
python training/prepare_manifests.py `
  --line-root dataset/UIT_HWDB_line/UIT_HWDB_line `
  --output runs/context-scratch/data

python training/prepare_htr.py `
  --data runs/context-scratch/data `
  --word-root dataset/UIT_HWDB_word/UIT_HWDB_word

python training/train_context_scratch.py `
  --data runs/context-scratch/data `
  --output runs/context-scratch/model
```

Mặc định, runner train 5 epoch ảnh từ, sau đó tối đa 60 epoch ảnh dòng, chọn checkpoint theo CER validation và theo dõi nhiệt GPU. Model, optimizer, AMP và tiến độ được lưu sau mỗi epoch. Chỉ dùng `--resume` để tiếp tục đúng run đã dừng; không chạy hai trainer vào cùng thư mục output.

Nhận dạng một ảnh bằng checkpoint mới, không có LLM:

```powershell
python training/infer_htr.py `
  --run runs/context-scratch/model `
  --image C:/OCR/sample-line.jpg
```

Run phải có `provenance.json` và `best.pdparams`. Công cụ nạp đúng kiến trúc và alphabet từ provenance; ảnh không cần nhãn tham chiếu. Đánh giá tập test chỉ thực hiện sau khi đã chọn cấu hình và checkpoint bằng validation.

## Kiểm tra

Các bài kiểm tra backend không gọi API ngoài:

```powershell
python -m unittest discover -s viz/backend -p "test_*.py"
python -m unittest discover -s training -p "test*.py"

Push-Location viz/frontend
npm run build
Pop-Location
```

## Tài liệu nghiên cứu và nguồn tham chiếu

- [UIT-HWDB — dataset và benchmark chữ viết tay tiếng Việt](https://arxiv.org/abs/2211.05407).
- [CRNN — nhận dạng chuỗi từ ảnh bằng CNN, RNN và CTC](https://arxiv.org/abs/1507.05717).
- [Puigcerver — CNN–BiLSTM cho nhận dạng chữ viết tay](https://www.jpuigcerver.net/pubs/jpuigcerver_icdar2017.pdf).
- [Nhận dạng dòng chữ viết tay bằng attention](https://arxiv.org/abs/2005.13044).
- [SVTR — mô hình thị giác cho nhận dạng văn bản](https://arxiv.org/abs/2205.00159).
- [Mã nguồn gốc tham chiếu](https://github.com/KhoaLeDang2375/Recognizing-Vietnamese-handwriting): các notebook và pipeline CRNN/SVTR ban đầu.

## Công nghệ sử dụng

PaddlePaddle · PaddleOCR · OpenCV · NumPy · FastAPI · Gradio · React · Vite · TypeScript · Tailwind CSS.
