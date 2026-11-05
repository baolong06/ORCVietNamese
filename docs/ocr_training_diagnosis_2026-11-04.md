# Chẩn đoán lỗi nhận dạng và quy trình train OCR — 04/11/2026

Đã xác nhận hai vấn đề có tác động đo được: cấu hình resize CRNN trên web lệch
với cấu hình đi kèm checkpoint, và tiền xử lý adaptive hiện tại làm giảm chất
lượng trên các ảnh UIT-HWDB đã cắt dòng. Checkpoint CRNN còn yếu đáng kể sau khi
sửa resize. Các thử nghiệm train tiếp SVTR hiện có chưa đem lại cải thiện lớn.

Phạm vi lần kiểm tra này: đọc notebook, cấu hình, log, trạng thái checkpoint;
đánh giá GPU chỉ suy luận; kiểm tra manifest/nhãn; không train thêm, không thay
trọng số, không gọi LLM để chấm điểm, không suy luận lại tập test chính thức.

## 1. Bằng chứng và khả năng tái lập

- Thư mục kết quả: [audit-20261104](E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/audit-20261104).
- [diagnose.py](E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/audit-20261104/diagnose.py): 9 đối chứng trên cùng 128 dòng lấy từ `val.tsv`, seed 20261104. Không thay model hay dữ liệu web.
- [fresh_ablations.json](E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/audit-20261104/fresh_ablations.json): từng dự đoán, kích thước tensor, hash checkpoint/dictionary/manifest và CER/WER.
- [crnn_full_validation.json](E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/audit-20261104/crnn_full_validation.json): đánh giá CRNN trên toàn bộ 574 dòng validation, giữ nguyên checkpoint giữa các cấu hình.
- [recomputed_metrics.json](E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/audit-20261104/recomputed_metrics.json): tính lại số lỗi từ các prediction đã lưu của những run SVTR trước.
- [data_checks.json](E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/audit-20261104/data_checks.json): kiểm tra nhãn/manifest hiện tại.

Ba đối chứng SVTR mới — ảnh gốc + greedy, safe crop + greedy, safe crop + beam —
đều khớp toàn bộ 128/128 dự đoán tương ứng trong kết quả 574 dòng đã lưu. Vì vậy
các số liệu lịch sử bên dưới được kiểm tra lại từ predictions và kiểm tra tái
lập trên một phần mẫu; không được gọi chúng là một lượt chạy mới toàn bộ 574 dòng.

CER = tổng edit distance ký tự / tổng ký tự tham chiếu. WER tính tương tự trên
từ tách bằng khoảng trắng. Exact match đòi hỏi đúng toàn bộ dòng, kể cả hoa/thường
và dấu câu. Các chỉ số dùng nhãn NFC, không gọi LLM để sửa đáp án.

## 2. CRNN: sai cấu hình suy luận và checkpoint yếu

Trước sửa, `rec_crnn_stage2.yml` đặt `Eval.dataset.transforms.RecResizeImg` là
`[3,48,800]`. `viz/backend/inference.py` lại khai báo `[3,32,640]` và truyền nó
qua `Global.rec_image_shape`. Tuy nhiên, mã `tools/infer_rec.py` của PaddleOCR
đọc transforms trong `Eval.dataset`; override ở `Global` không thay kích thước
resize đó. Nó còn bật `infer_mode=True`, cho phép chiều rộng động.

Có ba nguồn cấu hình khác nhau:

- Notebook/repo `CRNN/Stage 2/config.yml`: train/eval `[3,32,640]`, tối đa 50 epoch.
- Cấu hình đi kèm checkpoint thực tế tại `crnn-demo/CRNN/config_stage2.yml`: train/eval `[3,32,960]`, 30 epoch.
- Cấu hình web trước sửa: `[3,48,800]`.

Checkpoint `.states` thực tế ghi epoch 30, `acc=0.0`, `norm_edit_dis=0.53667024`.
Không được gán log 50 epoch trong repo cho checkpoint này như thể cùng một run.

Kết quả mới trên cùng 574 dòng, cùng safe crop, cùng trọng số, greedy decoder,
không LLM:

| Resize suy luận CRNN | CER | WER | Đúng toàn dòng |
| --- | ---: | ---: | ---: |
| 48 × 800, rộng động — cấu hình web cũ | 39,2471% | 90,0563% | 0/574 |
| 32 × 640, rộng động — theo notebook trong repo | 32,6709% | 82,2874% | 0/574 |
| 32 × 960, rộng động — theo cấu hình kèm checkpoint | 32,4002% | 82,1792% | 0/574 |

Sửa kích thước giảm 2.732 lỗi ký tự, tương đương 6,847 điểm phần trăm CER. Phần
lỗi còn lại vẫn rất lớn: không thể coi sửa resize là đã khắc phục chất lượng
CRNN. Bản thân checkpoint đã có `acc=0` trong metadata đánh giá của run đó.

Đã sửa duy nhất kích thước CRNN trong `rec_crnn_stage2.yml` và metadata trong
`viz/backend/inference.py` về `[3,32,960]`. Không đổi trọng số.

## 3. Adaptive preprocessing đang làm hỏng một phần tín hiệu ảnh

Hàm `adaptive_preprocess_for_ocr` dùng dilation kernel 15 × 15 để ước lượng nền,
sau đó lấy `255 - absdiff(background, gray)`. Với nét đen đủ dày, vùng giữa nét
vẫn đen sau dilation, nên hiệu bằng 0 và vùng đó bị chuyển thành trắng. Ở ảnh
kiểm tra, nét đặc trở thành đường viền rỗng. Bước denoise/crop tiếp theo cũng
thay đổi phân bố ảnh đầu vào so với ảnh train.

Đối chứng mới trên cùng 128 dòng validation; chỉ thay preprocessing/decoder:

| SVTR, giữ nguyên checkpoint | CER | WER | Đúng toàn dòng |
| --- | ---: | ---: | ---: |
| Ảnh gốc, greedy | 3,0338% | 10,4052% | 38/128 |
| Safe crop, greedy | 3,0222% | 10,3552% | 39/128 |
| Adaptive + safe crop, greedy | 5,7666% | 19,1596% | 11/128 |
| Safe crop, beam + thống kê ngôn ngữ | 2,4317% | 7,1036% | 59/128 |
| Adaptive + safe crop, beam + thống kê ngôn ngữ | 4,3654% | 13,3567% | 24/128 |

Với greedy, adaptive làm 96 dòng nhiều lỗi hơn, 5 dòng ít lỗi hơn, 27 dòng bằng
nhau. Với beam, số tương ứng là 84, 5 và 39. Beam chỉ khôi phục được một phần
thông tin đã suy giảm.

![Nét đặc bị biến thành nét viền sau preprocessing](E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/audit-20261104/preprocessing_thick_stroke.png)

[Hai ví dụ đầy đủ với nhãn và dự đoán](E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/audit-20261104/preprocessing_examples.png).
Đã xem trực tiếp hai ví dụ này; đây là kiểm tra có chọn mẫu, không phải kiểm tra
thị giác toàn bộ dataset. Không dùng hai hình để khẳng định mọi nhãn đều đúng.

Kết luận giới hạn ở các ảnh cắt dòng UIT-HWDB đã đo. Chưa chứng minh adaptive
luôn có hại cho ảnh điện thoại bị bóng/ánh sáng xấu. UI hiện mặc định tắt bước
này; nên giữ mặc định đó cho đến khi có bộ ảnh camera và đối chứng riêng.

## 4. Train tiếp SVTR giảm loss nhưng chưa cải thiện đủ

Tính lại từ predictions trên cùng 574 dòng:

| Run | Tiền xử lý / decoder | CER | WER | Đúng toàn dòng |
| --- | --- | ---: | ---: | ---: |
| Checkpoint gốc | Ảnh gốc / greedy | 3,5212% | 11,6966% | 172/574 |
| Fine-tune toàn mạng, epoch 1 | Ảnh gốc / greedy | 3,5989% | 12,0320% | 170/574 |
| Fine-tune toàn mạng, epoch 2 | Ảnh gốc / greedy | 3,6966% | 12,3783% | 164/574 |
| Checkpoint gốc | Safe crop / greedy | 3,3257% | 11,4045% | 174/574 |
| Frozen backbone, epoch 3 | Safe crop / greedy | 3,3057% | 11,2746% | 179/574 |
| Checkpoint gốc | Safe crop / beam | 2,6240% | 7,9961% | 243/574 |

Fine-tune toàn mạng dùng batch thật 2, tích lũy 4 bước, LR 1e-5, AMP, AdamW.
Mean train loss giảm 16,7057 → 16,2608, trong khi CER validation tăng. Early
stopping dừng sau 2 epoch không cải thiện. Đây là bằng chứng việc tối ưu train
loss không mang lại cải thiện trên development set trong run này.

Run đóng băng backbone dùng LR 5e-6, batch 2, tích lũy 4, safe crop. Sau 3 epoch,
chỉ giảm 8 lỗi ký tự trên 39.901 ký tự tham chiếu so với baseline cùng pipeline.
Không có nhiều seed hoặc khoảng tin cậy để khẳng định cải thiện này bền vững.

Gradient accumulation không biến batch thống kê của BatchNorm thành batch 8.
Tuy nhiên, file diagnostic hybrid khôi phục BN đã lưu chỉ có 1.473 lỗi so với
1.475 của bản fine-tune mới; chưa có bằng chứng BN là nguyên nhân chính. Không
quy lỗi cho batch nhỏ hoặc AMP chỉ từ cấu hình.

Beam giúp phần lớn mẫu nhưng vẫn có trường hợp sửa sai: trên 128 dòng mới, so
với greedy cùng safe crop, 48 dòng ít lỗi hơn, 10 dòng nhiều lỗi hơn, 70 dòng
bằng nhau. Trên 574 dòng, beam vẫn còn 331 dòng không khớp hoàn toàn. CER nhỏ
không đồng nghĩa phần lớn dòng dài sẽ đúng từng chữ.

## 5. Những vấn đề trong thiết kế train/đánh giá

**Quản lý checkpoint chưa thống nhất.** Model đang phục vụ vẫn là các trọng số
tải về trong `svtr-demo` và `crnn-demo`. Hash trong lượt đo mới được lưu trong
`fresh_ablations.json`. Metadata của SVTR đang dùng ghi best epoch 30,
`acc=0.13432835`; log SVTR Stage2 trong repo lại ghi `acc=0.18634424` và 35 epoch.
Notebook, log và checkpoint không thể được coi là một bộ bằng chứng duy nhất.

**Chọn checkpoint bằng exact accuracy chưa phù hợp khi CRNN toàn 0.** Cấu hình
train dùng `Metric.main_indicator=acc`. CRNN cần chọn theo corpus CER/WER có dấu
và giữ checkpoint theo chỉ số đó. `RecMetric.norm_edit_dis` của Paddle là
1 trừ khoảng cách chuẩn hóa trung bình, mặc định bỏ khoảng trắng; không thể
đọc nó trực tiếp như corpus CER có khoảng trắng.

**Khởi tạo pretrained cần được kiểm tra theo từng tham số.** Log Stage1 đi kèm
SVTR tải về báo bỏ `backbone.pos_embed` vì shape `[1,2400,128]` khác `[1,480,128]`,
và bỏ head 37 lớp để tạo head 163 lớp. Việc tạo head mới là có chủ đích. Nhưng
positional embedding mới nằm trong backbone được đóng băng ở Stage1; cần có
chính sách chuyển positional embedding hoặc cho phần mới học ngay. Stage2 mở
backbone nên chưa thể quy mọi lỗi cuối cùng cho chi tiết này. Cũng không có bằng
chứng toàn bộ backbone bị khởi tạo ngẫu nhiên.

**Augmentation cũ có thể làm mất bằng chứng về dấu/nét.** Notebook dùng blur,
shear giữ nguyên canvas và random erase với nhãn không đổi; xác suất bật bộ
augmentation là 0,8 ở CRNN repo, 0,5 ở SVTR và CRNN tải về. Đây là giả thuyết
cần ablation có/không từng phép, chưa phải nguyên nhân đã đo riêng. Run train
tiếp hiện tại chỉ dùng thay đổi sáng/tương phản nhẹ.

**Split và đánh giá chưa chứng minh khả năng tổng quát hóa độc lập.** CRNN notebook
chia ngẫu nhiên theo dòng, stratify độ dài; không chia theo người viết hay nguồn
tài liệu. Cấu hình đi kèm CRNN tải về dùng `test_data` làm Eval, vì vậy tập đó đã
tham gia chọn checkpoint của run đó. Notebook còn xây alphabet từ train + test;
đó là dùng thông tin vocabulary của test, khác với việc cập nhật gradient bằng
ảnh test, nhưng vẫn cần bỏ trong thiết kế benchmark mới.

Manifest mới đã tách nhóm nguồn và không có group giao nhau giữa train/val/test.
Tuy nhiên checkpoint khởi tạo đã được train trên dữ liệu lịch sử, gồm những
tài liệu nay mới cắt ra làm validation. Các điểm development hiện tại không phải
ước lượng sạch về người viết chưa từng thấy. Không đồng nhất group tài liệu với
writer ID khi dataset chưa cung cấp ánh xạ đã kiểm chứng.

**Một số giới hạn dữ liệu/hình học vẫn còn.** Check mới thấy 5.475 train, 574 val,
201 test đều tồn tại, nhãn trong TSV khớp JSON hiện tại sau NFC; không có chuỗi
non-NFC. Có 44 nhãn train và 5 val dài hơn 100 ký tự, trong khi cấu hình train
cũ giới hạn 100. Có 672 train và 70 val bị nén ngang khi ép height 48, width 800.
Trainer mới chấp nhận tối đa 125 ký tự và có kiểm tra điều kiện số bước CTC,
nhưng tính khả thi CTC không bảo đảm các nét nhỏ còn phân biệt được sau resize.

Dictionary hiện tại có 161 dòng và hai vị trí biểu diễn dấu cách sau khi Paddle
thêm space và blank; cả hai checkpoint nạp được head 163 lớp. Đây là vấn đề cần
làm sạch khi train model mới, nhưng chưa có bằng chứng alphabet hiện tại bị
đảo toàn cục. Không được tự đổi dictionary/head cho checkpoint cũ.

## 6. Hướng xử lý được hỗ trợ bởi bằng chứng

1. Giữ config CRNN đúng hợp đồng checkpoint `[3,32,960]`; mức lỗi còn cao cho
   thấy cần huấn luyện lại CRNN hoặc thay baseline, không gắn nhãn chất lượng
   tốt chỉ vì inference chạy thành công.
2. Đánh giá OCR gốc khi adaptive tắt; xây riêng bộ camera/shadow để thiết kế lại
   khử nền và đo ảnh hưởng trước khi bật tự động. Giữ UI gọn theo yêu cầu người dùng.
3. Tạo bộ kiểm tra nhãn các lỗi khó, nhất là document 230 và cặp dấu/hoa-thường,
   bằng đối chiếu ảnh thật. Check JSON tự động chưa chứng minh transcription đúng.
4. Chốt dữ liệu và alphabet NFC; split theo nguồn/người viết khi có ID đáng tin;
   bảo vệ một tập đánh giá mới không bị checkpoint pretrained hay việc dò tham
   số nhìn thấy. Word/line/paragraph phải dùng chung ranh giới nguồn.
5. Train lại có kiểm soát với baseline phục hồi được, audit tham số pretrained
   thực sự được nạp, backbone/head mới có lịch học rõ ràng, resize phù hợp dòng
   dài, augmentation giữ nét/dấu, chọn checkpoint bằng corpus CER/WER. Thử các
   thay đổi từng nhóm thay vì thay đồng thời để còn xác định nguyên nhân.
6. Chấm LLM như một tầng riêng: OCR-only, OCR+beam, OCR+beam+LLM trên cùng ảnh,
   ghi cả trường hợp LLM sửa hỏng tên riêng/số/từ hiếm. Ngưỡng sửa ít và prompt
   bảo thủ không chứng minh bản sửa sát ảnh. Lần nghiên cứu này chưa đo định
   lượng LLM và không công bố CER/WER cho tầng đó.

## Tài liệu gốc đã đối chiếu

- [UIT-HWDB](https://arxiv.org/abs/2211.05407): bộ ảnh tổng hợp chuyển từ chữ viết
  trực tuyến và các khó khăn đặc thù về dấu/chữ tiếng Việt. Chưa thể suy từ điểm
  trên ảnh UIT sang chất lượng ảnh điện thoại ngoài thực tế.
- [SVTR](https://arxiv.org/abs/2205.00159): nhận dạng bằng đặc trưng thị giác với
  local/global mixing; tên kiến trúc không bảo đảm chất lượng checkpoint cụ thể.
- [CRNN](https://arxiv.org/abs/1507.05717): đặc trưng ảnh, mô hình chuỗi và bước
  transcription; lỗi nhận dạng cần kiểm tra từ ảnh/sequence đến decoder.
- [Paddle BatchNorm2D](https://www.paddlepaddle.org.cn/documentation/docs/en/api/paddle/nn/BatchNorm2D_en.html): thống kê mini-batch khi train và moving statistics khi eval.

Mã PaddleOCR local là nguồn trực tiếp cho semantics CTC, preprocessing và metric
ở lần kiểm tra này. Các giả thuyết về augmentation/pretraining cần thí nghiệm
train riêng; không được trình bày chúng như nguyên nhân đã được chứng minh.
