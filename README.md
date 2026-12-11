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

Web demo có thêm bước LLM **chỉ nhận văn bản OCR, các ứng viên đọc và ngữ cảnh**, rồi chọn bản chép phù hợp. **Ảnh, ảnh preview và đường dẫn ảnh không được gửi đến API LLM.** Đây là tầng hỗ trợ khi chạy demo; nó không tham gia train và không được dùng để tính các chỉ số OCR của thực nghiệm.

Tầng demo bổ sung **embedding ngữ cảnh đa ngôn ngữ 384 chiều** và các khả năng
đọc từ xác suất CTC. Backend tính cosine giữa ứng viên với OCR gốc và ngữ cảnh
truy hồi; LLM nhận chữ cùng các điểm này, không cần nhận mảng 384 số thô.
LLM chỉ trả mã ứng viên; backend dựng văn bản từ đúng ứng viên OCR đã cung cấp.
Không tự thêm từ đồng nghĩa hay gọi LLM đọc ảnh để kiểm tra lại. Khi thiếu cách
đọc đúng trong danh sách, tầng này chưa thể khôi phục được chữ đó. Chi tiết nằm
trong [thiết kế hậu xử lý chỉ văn bản](docs/text_only_ocr_postprocessing_2026-11-07.md).

Có thêm thử nghiệm **trigram tiếng Việt** học từ 5.475 dòng train, lấy ý tưởng
từ bài giảng N-gram. Mô hình này chấm điểm các ứng viên OCR để LLM tham khảo;
không tự thêm từ hoặc nhận ảnh. `OCR_NGRAM_ENABLED=0` mặc định tắt vì cần đánh
giá đối chứng trước khi bật. Xem [nghiên cứu và kết quả thử nghiệm](docs/ngram_ocr_research_2026-12-01.md).

Đã bổ sung bốn kiến trúc OCR để đối chứng với ContextHTR: **CNN–BiLSTM–CTC,
CNN–BiGRU–CTC, CNN–TCN–CTC và CNN–Transformer–CTC**. Chúng dùng cùng dữ liệu,
học từ trọng số ngẫu nhiên và đánh giá bằng greedy CTC, không LLM hay bộ sửa
ngôn ngữ. Hàng đợi train đầy đủ đã bắt đầu; web có bảng trạng thái và chỉ mở
mô hình khi checkpoint hoàn tất. Xem [giao thức và hướng dẫn chạy](docs/ocr_baseline_suite_2026-12-01.md).

**Cập nhật 02/12/2026:** hàng đợi trên đã được thay bằng lượt train lại **cả năm
mô hình trên word, line và paragraph**. Manifest kiểm kê đủ 119.162 ảnh, giữ
train/validation/test theo nhóm nguồn. Mỗi mô hình chạy 5 epoch word và 60 epoch
line+paragraph, không giới hạn mẫu train. Paragraph dùng tách dòng từ ảnh và
CTC trên toàn nhãn đoạn; không có LLM. Xem [giao thức full corpus và theo dõi log](docs/full_corpus_training_2026-12-02.md).

Đang chuẩn bị chuyển bộ thực nghiệm sang **Kaggle T4 ×2**, chạy hai mô hình độc
lập đồng thời. Có thêm **HTR-ConvText**, mô hình thử nghiệm học mục tiêu ngữ cảnh
do LLM tạo chỉ từ dữ liệu train; năm mô hình đối chứng vẫn không dùng LLM.
Khi thiếu quota API, các mô hình OCR thuần được chạy trước. Xem [thiết kế, dữ
liệu phụ và trạng thái xác minh Kaggle](docs/kaggle_six_models_2026-12-02.md).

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
- Kiến trúc cải tiến đã hoàn tất **5 epoch ảnh từ và 60 epoch ảnh dòng từ trọng số ngẫu nhiên**. Checkpoint epoch dòng 58 đạt validation CER 4,77%, WER 15,53%; trên 201 ảnh test gốc đạt CER 7,65%, WER 22,16%, đều không dùng LLM. Đây không phải một tập đánh giá độc lập mới.
- **Web demo dùng sáu checkpoint full corpus đã train xong trên Kaggle T4.** Mặc định là CNN–BiLSTM–CTC, chọn joint epoch 28, macro CER test 12,82%. Các lựa chọn còn lại là CNN–BiGRU–CTC, ContextHTR, CNN–TCN–CTC, HTR–ConvText và CNN–Transformer–CTC; tất cả hỗ trợ ảnh từ/dòng/đoạn. Xem [hướng dẫn tích hợp checkpoint](docs/full_corpus_demo_2026-12-08.md). Checkpoint epoch 58 và CRNN/SVTR cũ được giữ để tham chiếu.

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
│   │   ├── llm_correction.py            # LLM chọn ứng viên OCR, chỉ nhận văn bản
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

Sáu checkpoint demo nằm trong `models/full-corpus-20261208/`, mỗi mô hình có
`best.pdparams`, provenance, deployment và kết quả test đã xác minh. Bộ này được
nhập từ output Kaggle bằng `training/deploy_full_corpus.py`, không tự tải qua
Git LFS. Sau khi giải nén, ba thư mục `dataset/UIT_HWDB_word/`, `dataset/UIT_HWDB_line/`
và `dataset/UIT_HWDB_paragraph/` xuất hiện tại máy local. File `viz/backend/.env`
được tạo từ `.env.example` để chứa cấu hình và API key riêng. Khi làm theo lệnh
train bên dưới, `runs/` chứa manifest, alphabet, checkpoint, dự đoán và báo cáo.
Các thư mục sinh ra này cùng môi trường `.venv/` được Git bỏ qua; chỉ checkpoint
đã chọn trong `models/context-htr-epoch58/` được đưa lên Git LFS.

Các bài kiểm tra nằm trong những file `test_*.py` ở `training/` và
`viz/backend/`. `training/` cũng giữ các script train/fine-tune và báo cáo của
những thực nghiệm trước để đối chiếu; sơ đồ trên ưu tiên pipeline cải tiến
hiện tại. LLM hậu xử lý của web không tham gia chấm test; riêng HTR–ConvText dùng
ngữ cảnh chỉ từ dữ liệu train làm mục tiêu phụ lúc huấn luyện.

## Chạy demo trên máy cá nhân

Các lệnh dưới đây dùng **PowerShell trên Windows**, chạy từ thư mục gốc của repo. Model demo mới dùng Python 3.11, PaddlePaddle GPU 3.2.2 và RTX 2070 Super 8 GB; không cần clone PaddleOCR để chạy HTR mới. Cần Node.js để build giao diện và driver/CUDA phù hợp với wheel Paddle GPU.

### 1. Tải mã nguồn và tạo môi trường

```powershell
git clone --branch BaoLong https://github.com/baolong06/ORCVietNamese.git
cd ORCVietNamese

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip

```

Cài **PaddlePaddle GPU tương thích driver/CUDA và hệ điều hành** theo [hướng dẫn chính thức](https://www.paddlepaddle.org.cn/install/quick). Phiên bản GPU 3.2.2 đã được dùng để kiểm tra pipeline train của dự án. Sau khi cài Paddle:

```powershell
python -m pip install -r viz/backend/requirements.txt
python -m pip install -r training/requirements.txt
python -c "import paddle; print(paddle.__version__); print('CUDA:', paddle.is_compiled_with_cuda())"
```

OCR của demo mới cần interpreter có Paddle GPU. Có thể đặt `HTR_PYTHON` trỏ
đến môi trường GPU riêng nếu FastAPI/Gradio chạy trong một môi trường khác.

### 2. Nhập sáu checkpoint Kaggle cho demo

```powershell
python training/deploy_full_corpus.py --archive C:/OCR/state.zip --destination models/full-corpus-20261208
git lfs install
git lfs pull --include="models/ocr-semantic-retrieval/**"
```

`state.zip` là output của lượt Kaggle đã hoàn tất cả sáu mô hình. Script kiểm tra
checkpoint, test, cách chia dữ liệu và mã nguồn; từ chối ghi đè thư mục đã tồn tại.
Model nạp alphabet từ provenance và backend kiểm tra SHA-256 khi nhận dạng.
Thư mục [models/ocr-semantic-retrieval](models/ocr-semantic-retrieval/README.md)
chứa model embedding CPU và index chỉ lấy từ văn bản train.

### 3. Cấu hình đường dẫn và API key LLM

Tạo file cấu hình backend:

```powershell
Copy-Item viz/backend/.env.example viz/backend/.env
```

Mở `viz/backend/.env`, thay các đường dẫn ví dụ bằng đường dẫn thật trên máy. Có thể dùng dấu `/` cho đường dẫn Windows:

```dotenv
OCR_BASELINE_SUITE=C:/OCR/ORCVietNamese/models/full-corpus-20261208
HTR_PYTHON=C:/OCR/ORCVietNamese/.venv/Scripts/python.exe
TEMP_DIR=C:/OCR/ORCVietNamese/temp_infer
VIZ_HOST=127.0.0.1
VIZ_PORT=7860
GRADIO_SHARE=0

# Claude qua gateway Zunef: chỉ dùng văn bản để chọn ứng viên OCR
OCR_LLM_PROVIDER=anthropic
ANTHROPIC_BASE_URL=https://claude-api.zunef.com/v1/ai
ANTHROPIC_MODEL=claude-sonnet-4-6
ANTHROPIC_AUTH_TOKEN=<token của bạn>
ANTHROPIC_CUSTOM_HEADERS="X-ZUNEF-CLIENT: claude-code"
API_TIMEOUT_MS=3000000
OCR_SEMANTIC_ENABLED=1
OCR_SEMANTIC_INDEX=models/ocr-semantic-retrieval
```

`ANTHROPIC_AUTH_TOKEN` được gửi bằng Bearer authentication cùng custom header
ở trên. Backend nối `/v1/messages` vào base URL của gateway. `API_TIMEOUT_MS`
tính theo mili giây; ví dụ 3.000.000 ms tương đương 3.000 giây. Có thể dùng
`OCR_LLM_TIMEOUT` để đặt thời gian chờ riêng theo giây, từ 1 đến 3.600 giây.
Khi chuyển từ provider cũ, xóa các biến `OCR_LLM_API_KEY`, `OCR_LLM_BASE_URL`,
`OCR_LLM_MODEL`, `OCR_LLM_TIMEOUT` và `ANTHROPIC_API_KEY` không còn dùng để tránh
chúng ghi đè cấu hình gateway. Để dùng API Anthropic trực tiếp, thay bằng:

```dotenv
OCR_LLM_PROVIDER=anthropic
OCR_LLM_BASE_URL=https://api.anthropic.com
OCR_LLM_MODEL=<ID model Claude xử lý văn bản>
OCR_LLM_API_KEY=<Anthropic API key>
```

Backend cũng nhận các biến `MISTRAL_MODEL`, `MISTRAL_BASE_URL`, `MISTRAL_API_KEY`,
hoặc `OPENAI_MODEL`, `OPENAI_BASE_URL`, `OPENAI_API_KEY`, hoặc `ANTHROPIC_MODEL`,
`ANTHROPIC_BASE_URL`, `ANTHROPIC_API_KEY`/`ANTHROPIC_AUTH_TOKEN`; biến `OCR_LLM_*`
có ưu tiên cao hơn. Biến môi trường của tiến trình có ưu tiên hơn file `.env`.
Khởi động lại backend sau khi đổi cấu hình.

Với API tương thích OpenAI, đặt `OCR_LLM_PROVIDER=openai`, chọn
`OCR_LLM_BASE_URL`, `OCR_LLM_MODEL` và `OCR_LLM_API_KEY` của dịch vụ.
Với Mistral, dùng `OCR_LLM_PROVIDER=mistral`, base URL
`https://api.mistral.ai/v1` và model chat có trong tài khoản.

**API key chỉ đặt ở backend.** File `.env` được Git bỏ qua; không đưa key vào README, commit hoặc biến frontend `VITE_*`.

Khi nhận dạng trên web, ảnh chỉ đi vào OCR local. API LLM nhận văn bản OCR, tối đa năm ứng viên CTC bổ sung mỗi dòng, điểm cosine và tối đa ba ngữ cảnh train. Kể cả model có khả năng nhìn ảnh cũng chỉ nhận nội dung văn bản; không có tùy chọn gửi ảnh hay lượt đọc ảnh bổ sung. Giao diện chỉ hiện một kết quả cuối cùng và nút sao chép; API vẫn giữ `results` OCR gốc, `changes` và các đoạn chưa chắc. Nếu thiếu key, API hết hạn mức, timeout hoặc chọn ID không hợp lệ, ứng dụng giữ kết quả OCR. `/healthz` và kết quả LLM công bố `input_mode=text_only`, `images_sent=false`. Chưa có đánh giá toàn tập chứng minh mức cải thiện chung của tầng LLM chỉ văn bản.

### 4. Build giao diện và chạy demo

```powershell
Push-Location viz/frontend
npm ci
npm run build
Pop-Location

python viz/backend/server.py
```

Mở [http://127.0.0.1:7860/#demo](http://127.0.0.1:7860/#demo), chọn loại ảnh
**word / line / paragraph**, tải ảnh và chọn một trong sáu mô hình. Mặc định
CNN–BiLSTM–CTC chạy OCR thuần; tùy chọn hỗ trợ LLM cho ảnh từ/dòng chỉ gửi văn bản,
không gửi ảnh. `/healthz` trả checkpoint đang dùng, `/api/comparison` trả kết quả
test của sáu mô hình. HTR–ConvText dùng ngữ cảnh khi train, không cần API khi chạy.

Để phát triển frontend riêng, chạy `npm run dev` trong `viz/frontend` và giữ
backend chạy ở cổng 7860. Backend đưa ảnh gốc vào pipeline grayscale/crop/resize
của model mới; không áp bước khử nền adaptive của demo cũ.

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
