# BÁO CÁO KỸ THUẬT: LUỒNG THỰC THI END-TO-END NHẬN DIỆN CHỮ VIẾT TAY TIẾNG VIỆT

**Dự án:** Vietnamese Handwriting OCR (DS107 - UIT-HWDB)
**Tài liệu tham chiếu:** Source code `app.py`, `viz/backend/server.py`, `viz/backend/inference.py`, `rec_svtr_stage2.yml`, `vietnamses_dict.txt`
**Ngày lập:** 2026-11-06

---

## 1. Mở đầu & Ca kiểm thử cụ thể (Concrete Example)

Để minh họa toàn bộ quá trình hệ thống tiếp nhận, xử lý và trích xuất chữ viết tay, ta xét một mẫu thử thực tế từ tập dữ liệu `test_data` của UIT-HWDB:

* **Mẫu kiểm thử:** `test_data/251/13.jpg` (dòng chữ viết tay thứ 13, tài liệu số 251)
* **Kích thước ảnh gốc:** $1248 \times 74$ pixels (ảnh RGB/Grayscale nền sáng, mực xanh/đen, có hiện tượng nét chữ nghiêng và dấu thanh xếp chồng)
* **Ground Truth (Nhãn chuẩn):**
  > `"đổi mới phương thức lãnh đạo của cấp ủy Đảng theo phương châm"`
  >

Dưới đây là hành trình chi tiết 5 giai đoạn từ khi người dùng tải ảnh lên giao diện cho đến khi chuỗi văn bản cuối cùng được trả về.

---

## 2. Chi tiết 5 giai đoạn thực thi trong hệ thống

```mermaid
flowchart TD
    A["Giai đoạn 1: Input & Ingestion\n(Upload ảnh dòng text)"] --> B["Giai đoạn 2: Image Preprocessing\n(Adaptive Preprocess & Safe Crop)"]
    B --> C["Giai đoạn 3: Tensor Standardization\n(Resize 48x800 & Normalization)"]
    C --> D["Giai đoạn 4: Neural Forward Pass\n(SVTRNet -> Neck -> CTC Head)"]
    D --> E["Giai đoạn 5: CTC Decoding & Text Postprocessing\n(Greedy Search, De-dup, Blank Removal, NFC)"]
    E --> F["Kết quả dự đoán:\n'đải mới phương thức lãnh đạc của cấp ủy Đảng theo nhương châm'"]
```

---

### GIAI ĐOẠN 1: Tiếp nhận dữ liệu đầu vào (Input & Client Ingestion)

1. **Người dùng thao tác:**
   - Người dùng kéo thả file `13.jpg` vào component `UploadCard.tsx` trên giao diện web (React/Vite).
   - Thiết lập cấu hình:
     - `Architecture`: **SVTR (High Accuracy)** (ảnh tensor `3×48×800`).
     - `Adaptive Preprocessing`: **ON** (kích hoạt khử nhiễu & cân bằng sáng).
2. **Truyền tải mạng:**
   - React Hook `useGradioInfer` đóng gói file thành `Blob/File` và gọi tới backend thông qua client:
     ```typescript
     client.predict("/infer", [imageFile, "SVTR (High Accuracy)", true]);
     ```
   - Server FastAPI (`server.py`) nhận request tại endpoint `/gradio` hoặc hàm `infer()`. Ảnh được chuyển đổi sang đối tượng `PIL.Image.Image` chuẩn RGB.

---

### GIAI ĐOẠN 2: Tiền xử lý thị giác (Vision Preprocessing Pipeline)

Quy trình nằm tại `viz/backend/inference.py`:

#### Bước 2.1: Chuẩn hóa sáng và lọc nhiễu (`adaptive_preprocess_for_ocr`)

1. **Chuyển Grayscale:**
   $I_{gray} = 0.299 R + 0.587 G + 0.114 B$
2. **Khử nhiễu không phá hủy nét (`fastNlMeansDenoising`):**
   - Áp dụng bộ lọc Non-Local Means với tham số cường độ $h=10$.
   - **Tác dụng:** Loại bỏ hạt nhiễu cảm biến camera/scanner nhưng bảo toàn nguyên vẹn độ sắc nét của các dấu nhỏ như dấu hỏi (`?`), dấu ngã (`~`), dấu sắc (`/`).
3. **Ước lượng nền & Khử loang lổ (Illumination Normalization):**
   - Dùng phép toán hình thái học (Morphological Dilation) với kernel chữ nhật lớn $15 \times 15$:
     $$
     Background = \text{Dilation}(I_{gray}, K_{15\times 15})
     $$
   - Nét chữ mảnh bị triệt tiêu hoàn toàn trong ảnh $Background$, chỉ còn lại nền giấy loang lổ.
   - Lấy hiệu số tuyệt đối và đảo mức xám:
     $$
     I_{norm} = 255 - |Background - I_{gray}|
     $$
   - Kết quả: Nền trở nên trắng đồng nhất ($255$), nét mực trở thành đen đậm.
4. **Tăng cường tương phản:** Co giãn histogram về toàn dải $[0, 255]$ bằng `cv2.normalize(norm_type=NORM_MINMAX)`.

#### Bước 2.2: Cắt biên bảo toàn chữ (`safe_crop_text_band` & `adaptive_crop_text_region`)

1. Nhị phân hóa Otsu (`THRESH_BINARY_INV + THRESH_OTSU`) để xác định ma trận điểm ảnh mực ($Ink$).
2. Tính histogram hình chiếu ngang: $RowInk(y) = \sum_{x} Ink(y, x)$.
3. Đóng vùng biên theo chiều dọc bằng phép `MORPH_CLOSE` với kernel $h_{kernel} = \max(3, 0.025 \times H)$.
4. **Kiểm tra ngưỡng an toàn (Safety Condition):**
   - Tính lượng mực được giữ lại:
     $$
     Retained = \frac{\sum_{y=top}^{bottom} RowInk(y)}{\sum_{y=0}^{H} RowInk(y)}
     $$
   - Chỉ cắt khi: $\frac{bottom - top}{H} < 0.6$ và $Retained \ge 0.98$ (giữ tối thiểu 98% lượng nét).
   - Thêm lề đệm $12\%$ chiều cao nhằm tránh cắt cụt các dấu thanh cao (như dấu hỏi trên chữ `Đ`, `Ổ`).

---

### GIAI ĐOẠN 3: Chuẩn hóa Tensor vào mạng (Tensor Standardization)

Mô hình SVTR yêu cầu tensor đầu vào có kích thước cố định $B \times 3 \times 48 \times 800$:

1. **Giữ nguyên tỷ lệ khung hình (Aspect-ratio Preserving Resize):**
   - Chiều cao cố định: $H_{target} = 48$.
   - Chiều rộng mới tính theo tỷ lệ:
     $$
     W_{target} = \min\left(800, \left\lceil 48 \times \frac{W_{cropped}}{H_{cropped}} \right\rceil\right)
     $$
   - Ví dụ ảnh sau khi crop có kích thước $1120 \times 65$ $\rightarrow W_{target} = \min(800, \lceil 48 \times 17.23 \rceil) = \min(800, 828) = 800$.
2. **Chuẩn hóa giá trị Pixel:**
   $$
   x_{normalized} = \frac{x}{127.5} - 1.0 \quad \in [-1.0, 1.0]
   $$
3. **Zero Padding:**
   - Khởi tạo tensor zero $[3, 48, 800]$.
   - Gán ảnh đã resize vào phần bên trái của tensor: `tensor[:, :, 0:W_target] = image`.
   - Vùng từ $W_{target}$ đến $800$ được đệm bằng giá trị 0 (hoặc giá trị nền chuẩn hóa).

---

### GIAI ĐOẠN 4: Truyền thẳng qua mạng nơ-ron (Neural Network Forward Pass)

Lệnh thực thi chạy qua PaddleOCR subprocess (`tools/infer_rec.py -c rec_svtr_stage2.yml`):

1. **Patch Embedding (Stem):**
   - Tích chập biến đổi ảnh $3 \times 48 \times 800$ thành các feature patches liên tục.
2. **SVTRNet Backbone (3 stages phân cấp):**
   - **Stage 1 (Local):** 3 block Transformer với cơ chế **Local Mixer** (kích thước cửa sổ $7 \times 11$). Chuyên sâu trích xuất đặc trưng hình thái cục bộ: vòng móc chữ `g`, mũ `^` của `ơ`, `ư`, thanh ngang chữ `đ`.
   - **Stage 2 (Local + Global):** 6 block kết hợp Local và Global Attention, học cách liên kết giữa phụ âm và dấu thanh lân cận.
   - **Stage 3 (Global Mixer):** 9 block Transformer với Multi-Head Self-Attention trên toàn bộ chiều dài đặc trưng. Nắm bắt ngữ cảnh câu dài (ví dụ: chữ `"phương"` thường đi kèm với `"thức"` hoặc `"châm"`).
3. **Neck (SequenceEncoder):**
   - Reshape & chiếu không gian đặc trưng về kích thước bước thời gian $T = 200$.
4. **CTC Head:**
   - Lớp Linear phân loại ánh xạ $256 \rightarrow 163$ kênh đầu ra (gồm ký tự từ điển, dấu cách, và ký tự đặc biệt blank).
   - Softmax tạo ma trận xác suất kích thước:
     $$
     P \in \mathbb{R}^{200 \times 163}
     $$

     Trong đó $T = 200$ là số lát cắt thời gian theo trục ngang, và $C = 163$ là số lớp ký tự.

---

### GIAI ĐOẠN 5: Giải mã CTC & Hậu xử lý văn bản (Decoding & Formatting)

```mermaid
flowchart TD
    subgraph Input["Đầu vào Giai đoạn 5"]
        A["Ma trận xác suất P: [200, 163]\n(200 lát cắt thời gian x 163 lớp ký tự)"]
    end

    subgraph Step1["1. Greedy Argmax Decoding"]
        B["Tại mỗi bước t: c_t = argmax P(t, :)\n(Lấy ký tự có điểm cao nhất)"]
        C["Chuỗi thô (Raw Sequence có lặp âm):\n[blank, blank, 'đ', 'đ', 'ả', 'i', blank, ' ', 'm', 'm', 'ớ', 'ớ', 'i', ...]"]
    end

    subgraph Step2["2. Quy tắc nén CTC (Collapse & Remove Blanks)"]
        D["Bước 2a: Gộp lặp ký tự kề nhau\n'đ','đ' -> 'đ'; 'ớ','ớ' -> 'ớ'\n-> [blank, 'đ', 'ả', 'i', blank, ' ', 'm', 'ớ', 'i', ...]"]
        E["Bước 2b: Xóa bỏ toàn bộ token blank (index=0)\n-> 'đải mới phương thức lãnh đạc của cấp ủy Đảng theo nhương châm'"]
    end

    subgraph Step3["3. Đánh giá & Chuẩn hóa văn bản"]
        F["Tính độ tin cậy trung bình (Confidence Score)\nTrung bình cộng xác suất các lát cắt sinh chữ = 93.32%"]
        G["Chuẩn hóa Unicode chuẩn NFC\nunicodedata.normalize('NFC', text)\n(Ghép thân chữ và dấu thành 1 ký tự chuẩn)"]
    end

    subgraph Output["Đầu ra cuối cùng"]
        H["JSON Response trả về client:\ntext: 'đải mới phương thức lãnh đạc của cấp ủy Đảng theo nhương châm'\nconf: 0.9332 | elapsed: 1.18s"]
    end

    A --> B --> C --> D --> E --> F --> G --> H
```

1. **Greedy Argmax Decoding (Best Path):**
   Tại mỗi bước thời gian $t \in [1..200]$, chọn chỉ số ký tự có xác suất lớn nhất:

   $$
   c_t = \arg\max_{k \in [0..162]} P(t, k)
   $$

   Kèm độ tin cậy tương ứng $s_t = \max P(t, k)$.

   *Minh họa chuỗi raw sinh ra bởi CTC:*
   `[blank, blank, 'đ', 'đ', 'ả', 'i', blank, ' ', 'm', 'm', 'ớ', 'ớ', 'i', blank, ...]`
2. **Quy tắc nén CTC (Collapse Consecutive Duplicates & Remove Blanks):**

   - Bước a: Gộp các ký tự trùng lặp liên tiếp:
     `'đ', 'đ' -> 'đ'`; `'ớ', 'ớ' -> 'ớ'`
   - Bước b: Xóa bỏ token `blank` (index = 0):
     Chuỗi trở thành: `"đải mới phương thức lãnh đạc của cấp ủy Đảng theo nhương châm"`
3. **Tính độ tin cậy trung bình (Confidence Score):**

   $$
   \text{Confidence} = \frac{1}{|Varying|} \sum_{t \in text\_steps} s_t = 0.9332 \quad (93.32\%)
   $$
4. **Chuẩn hóa Unicode chuẩn NFC:**

   - Văn bản được đưa qua hàm `unicodedata.normalize('NFC', text)`.
   - Đảm bảo các nguyên âm có dấu được biểu diễn dưới dạng tổ hợp thống nhất (ví dụ chữ `đ` và `ả` là single codepoint thay vì ký tự gốc + combining mark).

---

## 3. Kết quả đầu ra & Phân tích chất lượng mẫu kiểm thử

### 3.1. Phản hồi JSON thực tế từ Backend

```json
{
  "ok": true,
  "results": [
    {
      "text": "đải mới phương thức lãnh đạc của cấp ủy Đảng theo nhương châm",
      "conf": 0.9331773519515991
    }
  ],
  "elapsed": 1.18,
  "model": "SVTR",
  "preprocessed": true,
  "processed_image": "data:image/jpeg;base64,...",
  "error": null
}
```

### 3.2. Đánh giá sai số chi tiết trên mẫu kiểm thử

| Đối tượng so sánh                   | Nội dung văn bản                                                                |
| ---------------------------------------- | ---------------------------------------------------------------------------------- |
| **Ground Truth (Kỳ vọng)**       | `đổi mới phương thức lãnh đạo của cấp ủy Đảng theo phương châm` |
| **SVTR Dự đoán**                | `đải mới phương thức lãnh đạc của cấp ủy Đảng theo nhương châm` |
| **CRNN Dự đoán (Đối chứng)** | `tản mn phaưng cha lành, đuo củn cấp cy điểng dhc đưng chân`          |

* **Đánh giá định lượng trên SVTR:**
  - Tổng số ký tự chuẩn ($N_c$): 61 ký tự.
  - Số ký tự sai khác (Levenshtein distance $S_c$): 3 lỗi.
    1. `"đổi"` $\rightarrow$ `"đải"` (nhầm dấu hỏi trên `o` thành chữ `a` có dấu hỏi)
    2. `"đạo"` $\rightarrow$ `"đạc"` (chữ viết tay nét `o` khép không kín và dính nét giống chữ `c`)
    3. `"phương"` $\rightarrow$ `"nhương"` (nét nối vội giữa hai chữ làm cụm `ph` bị biến dạng thành `nh`)
  - **CER (Character Error Rate):** $\frac{3}{61} \approx \mathbf{4.92\%}$
  - **WER (Word Error Rate):** Sai 3 trên 13 từ $\approx \mathbf{23.08\%}$
  - **NED (Normalized Edit Distance):** $\mathbf{0.0492}$

---

## 4. Tóm tắt kết luận

Ví dụ thực chứng trên cho thấy:

1. Hệ thống xử lý hoàn chỉnh một ảnh viết tay từ khâu lọc nhiễu, cân bằng ánh sáng, chuẩn hóa hình học cho tới giải mã sequence-to-sequence trong thời gian khoảng **~1.1s**.
2. **SVTR giữ được cấu trúc ngữ nghĩa câu rất tốt** (hầu hết các từ phức tạp như `phương thức`, `lãnh`, `cấp ủy Đảng` đều nhận diện chính xác 100%).
3. Các lỗi phát sinh chủ yếu rơi vào các nét biến dạng cục bộ (dính nét `ph` $\rightarrow$ `nh`) hoặc dấu phụ viết lướt — khẳng định kết luận trong bài báo UIT-HWDB về độ khó đặc thù của chữ viết tay tiếng Việt.

---

## 5. Diễn giải toàn bộ quá trình dành cho người mới bắt đầu (Beginner's Guide)

> **Mục tiêu:** Phần này tóm lược và "dịch" toàn bộ quá trình kỹ thuật phức tạp từ Phần 1 đến Phần 4 sang ngôn ngữ đời thường, dùng các hình ảnh ẩn dụ trực quan để bất kỳ ai mới tiếp cận về Trí tuệ nhân tạo (AI) và Nhận diện chữ viết (OCR) đều có thể hiểu tường tận cách hệ thống vận hành.

---

### 5.1. Bức tranh trực giác 4 bước của toàn bộ hệ thống

Hãy tưởng tượng bạn giao cho một **người thẩm định chữ viết tay (AI)** một bức ảnh chụp trang vở:

```
[Ảnh gốc nhiều nhiễu, lóa sáng]
               │
               ▼  (1. Rửa ảnh & Gọt khung)
[Ảnh sạch bóng loáng, chữ đen nền trắng tinh, căn thẳng hàng]
               │
               ▼  (2. Ép vào khung kính chuẩn 48x800)
[Khuôn ảnh số hóa: Chiều cao chuẩn 48px, thêm khoảng trống lót tay]
               │
               ▼  (3. Kính lúp soi nét: Soi chi tiết & Đọc hiểu ngữ cảnh)
[Bảng 200 lát cắt mỏng quét từ trái sang phải, chấm điểm chữ]
               │
               ▼  (4. Bộ lọc chống nói lắp CTC & Ép khuôn tiếng Việt)
[Chuỗi văn bản hoàn chỉnh xuất ra màn hình]
```

---

### 5.2. Bước 1: "Rửa ảnh" và "Gọt khung viền" (Ứng với Giai đoạn 1 & 2)

* **Vấn đề thực tế:** Ảnh chụp bằng điện thoại thường bị bóng tay đổ xuống, ánh đèn vàng loang lổ, giấy bị ố vàng, hoặc có chấm li ti của bụi camera. Nếu đưa thẳng vào AI, nó sẽ tưởng vết ố là dấu chấm (`.`) hay dấu phẩy (`,`).
* **Hệ thống làm gì để giải cứu bức ảnh?**
  1. **Khử sạn nhiễu (Denoise):** Dùng thuật toán lọc các hạt bụi li ti nhưng tuyệt đối giữ nguyên độ sắc cạnh của các nét bút mảnh (như râu chữ `ơ`, móc chữ `ư`).
  2. **Tách mực khỏi giấy (Cân bằng sáng):** Hệ thống dùng một "chổi quét mờ" thật lớn ($15 \times 15$ pixel) quét qua bức ảnh. Nét chữ thanh mảnh sẽ biến mất, chỉ còn trơ lại nền giấy loang lổ. Sau đó lấy ảnh gốc trừ đi nền giấy này. Kết quả: **Nền giấy biến thành màu trắng tinh khiết $100\%$, nét mực trở thành màu đen đậm rõ ràng**.
  3. **Cắt tỉa an toàn (Safe Crop):** Cắt bớt phần lề trắng thừa thãi xung quanh dòng chữ để chữ to rõ hơn. Nhưng hệ thống được cài một **chốt an toàn thông minh**: *Chỉ được cắt khi đảm bảo giữ lại ít nhất $98\%$ lượng nét mực* và luôn chừa lại $12\%$ lề đệm phía trên và dưới, đề phòng trường hợp cắt phạm vào dấu hỏi, dấu ngã trên đầu các chữ viết hoa như `Đ`, `Ổ`.

---

### 5.3. Bước 2: Ép vào "khuôn kính chuẩn" (Ứng với Giai đoạn 3)

* **Vấn đề thực tế:** Bức ảnh sau khi cắt có thể dài ngắn tùy ý (ví dụ có ảnh dài $1200\text{ px}$, có ảnh chỉ dài $500\text{ px}$). Nhưng mô hình toán học bên trong mạng nơ-ron chỉ chấp nhận **duy nhất một kích thước cố định: Cao 48 pixel và Rộng 800 pixel**.
* **Hệ thống giải quyết:**
  - Thu nhỏ chiều cao ảnh về đúng $48\text{ px}$, chiều rộng co giãn theo đúng tỷ lệ để chữ không bị méo mó (không bị mập ra hay ốm đi bất thường).
  - Đặt ảnh dán sát về phía bên trái của chiếc khung kính $800\text{ px}$.
  - Phần thừa còn trống bên phải sẽ được tô màu xám trung tính (Zero padding).
  - Đổi các số điểm ảnh từ dải $[0..255]$ về dạng số thực $[-1.0 .. 1.0]$ để các nơ-ron tính toán mượt mà nhất.

---

### 5.4. Bước 3: Đọc chữ qua "Kính lúp 2 tròng" SVTRNet (Ứng với Giai đoạn 4)

Mô hình SVTRNet là một mạng Transformer tiên tiến. Nó hoạt động giống hệt như một chuyên gia đeo một **chiếc kính lúp có 2 tròng mắt**:

1. **Tròng mắt 1 - Kính lúp phóng to soi chi tiết nhỏ (Local Mixer):**
   - Chỉ soi vào các ô nhỏ kích thước $7 \times 11$ pixel.
   - Chuyên phát hiện các đặc trưng tinh xảo của tiếng Việt: Nét gạch ngang ở cổ chữ `đ`, dấu mũ nhọn của chữ `â`, dấu móc của chữ `ơ`, cái bụng khép kín của chữ `o` hay cái bụng mở của chữ `c`.
2. **Tròng mắt 2 - Kính viễn vọng nhìn toàn bộ câu văn (Global Mixer):**
   - Soi bao quát toàn bộ chiều dài câu văn.
   - Giúp AI "đoán nghĩa": Ví dụ khi đã nhận ra chữ `"phương"` và chữ `"thức"` ở phía trước, thì ở cuối câu, cụm nét mờ mờ có khả năng rất cao là chữ `"châm"` (trong thành ngữ *"phương thức ... phương châm"*).
3. **Kết quả soi:**
   - AI chia chiều dài ảnh thành **200 lát cắt mỏng** từ trái sang phải.
   - Tại mỗi lát cắt, nó xuất ra một danh sách điểm số cho **163 ký tự có thể xảy ra**.

---

### 5.5. Bước 4: Chữa bệnh "nói lắp" CTC và Ra văn bản cuối cùng (Ứng với Giai đoạn 5)

Đây là bước kỳ diệu nhất để biến các lát cắt toán học thành câu chữ hoàn chỉnh.

```mermaid
flowchart TD
    subgraph S1["1. Ma trận đầu ra từ mạng nơ-ron"]
        A["Ma trận xác suất P: 200 lát cắt x 163 lớp ký tự"]
    end

    subgraph S2["2. Quét chọn điểm cao nhất (Greedy Argmax)"]
        B["Lát cắt 1..2: [blank], [blank]\nLát cắt 3..5: 'đ', 'đ', 'đ'\nLát cắt 6..7: 'ả', 'ả'\nLát cắt 8: 'i'\nLát cắt 9: [blank]\nLát cắt 10: ' '\nLát cắt 11: [blank]\nLát cắt 12..13: 'm', 'm' ..."]
        C["Chuỗi thô (Bị lặp âm do nét rộng):\n[blank], [blank], 'đ', 'đ', 'đ', 'ả', 'ả', 'i', [blank], ' ', [blank], 'm', 'm', 'ớ', 'ớ', 'i' ..."]
    end

    subgraph S3["3. Quy tắc nén CTC (CTC Collapse & Blank Removal)"]
        D{"Quy tắc 1: Ký tự giống nhau\nđứng sát liền kề?"}
        E["Gộp lại thành 1 ký tự duy nhất:\n'đ','đ','đ' -> 'đ'\n'ả','ả' -> 'ả'\n'm','m' -> 'm'"]
        F{"Quy tắc 2: Ký tự [blank]?"}
        G["Xóa bỏ toàn bộ [blank]\n(Chỉ giữ lại chữ cái và dấu cách ' ')"]
        H["Chuỗi chữ cái sau khi nén:\n'đải mới phương thức lãnh đạc của cấp ủy Đảng theo nhương châm'"]
    end

    subgraph S4["4. Hậu xử lý & Chuẩn hóa hiển thị"]
        I["Tính độ tin cậy trung bình: Confidence = 93.3%"]
        J["Chuẩn hóa Unicode NFC: unicodedata.normalize('NFC')\n(Gộp thân chữ và dấu thành 1 ký tự chuẩn Unicode)"]
        K["Văn bản xuất ra màn hình giao diện (JSON Response)"]
    end

    A --> B --> C --> D
    D -- "Có lặp liền kề" --> E --> F
    D -- "Không lặp" --> F
    F -- "Là [blank]" --> G --> H
    F -- "Là ký tự thường" --> H
    H --> I --> J --> K
```

* **Tại sao AI bị "nói lắp"?**
  Vì 1 chữ viết tay (như chữ `đ`) có bề ngang khá dày, máy scan quét qua nó mất tận 3-4 lát cắt. Tại lát cắt nào AI cũng thấy chữ `đ`.
  Kết quả đọc thô tại 200 lát cắt sẽ bị lặp từ như người nói lắp:

  ```text
  [blank], [blank], 'đ', 'đ', 'đ', 'ả', 'ả', 'i', [blank], ' ', 'm', 'm', 'ớ', 'ớ', 'i' ...
  ```

  *(Ký hiệu `[blank]` là các lát cắt mà máy quét chỉ thấy khoảng giấy trắng trống không có nét mực).*
* **Quy tắc giải mã CTC siêu thông minh:**

  1. **Hễ thấy các chữ cái giống nhau đứng sát nhau thì gộp lại thành 1:**  
     `'đ', 'đ', 'đ'` $\rightarrow$ thành đúng một chữ **`'đ'`**.  
     `'ớ', 'ớ'` $\rightarrow$ thành đúng một chữ **`'ớ'`**.
  2. **Xóa sổ toàn bộ các ký hiệu `[blank]`:**  
     Vì chúng chỉ đóng vai trò phân cách lúc quét ảnh. Sau khi xóa đi, chuỗi chữ cà lăm lập tức trở thành câu chữ tự nhiên:  
     `"đải mới phương thức lãnh đạc của cấp ủy Đảng theo nhương châm"`
  3. **Nếu có 2 chữ giống nhau thật sự ngoài đời (như từ 'xoong' có 2 chữ 'o') thì sao?**  
     Người viết khi viết xong chữ `o` thứ nhất sẽ nhấc bút để viết chữ `o` thứ hai, ở giữa hai chữ bắt buộc sẽ có một khoảng hở nhỏ xuất hiện token `[blank]`:  
     `'o', 'o', [blank], 'o', 'o'` $\rightarrow$ Gộp lặp: `'o', [blank], 'o'` $\rightarrow$ Xóa blank: Ta thu được chuẩn xác chữ **`"oo"`**!
  4. **Chuẩn hóa chữ tiếng Việt (Unicode NFC):**  
     Ghép thân chữ và dấu thành một khối thống nhất để khi người dùng copy dán vào Word, Zalo, Excel không bao giờ bị lỗi nhảy phông chữ hay mất dấu.

---

### 5.6. Tổng kết: Tại sao AI vẫn có lúc đọc sai? (Phân tích ca kiểm thử)

Nhìn vào kết quả của mẫu thử:

* **Chuẩn:** `"đổi mới phương thức lãnh đạo của cấp ủy Đảng theo phương châm"`
* **AI đọc:** `"đải mới phương thức lãnh đạc của cấp ủy Đảng theo nhương châm"`

Người mới có thể dễ dàng hiểu tại sao AI lại sai 3 chỗ này:

1. `"đổi"` $\rightarrow$ `"đải"`: Người viết ngoáy dấu hỏi và dấu mũ liền vào nhau, tròng mắt Local Mixer nhìn lướt qua thấy nét cong giống chữ `a` kèm dấu hỏi (`ả`).
2. `"đạo"` $\rightarrow$ `"đạc"`: Nét chữ `o` viết tay khép không kín miệng, để hở một khe nhỏ làm AI nhìn nhầm thành chữ `c`.
3. `"phương"` $\rightarrow$ `"nhương"`: Nét gạch của chữ `p` nối vội với chữ `h` dính liền thành một nét thẳng đứng có bụng, rất giống chữ `nh`.

**Đánh giá chung:** Dù sai 3 ký tự vụn vặt do nét chữ viết tháu, mô hình **SVTR** đạt độ chính xác ký tự lên đến **$95.08\%$** (CER chỉ $4.92\%$) và bắt trúng $100\%$ các từ quan trọng phức tạp, vượt trội hoàn toàn so với mô hình cũ CRNN (vốn đọc sai nát cả câu văn với tỉ lệ lỗi $>40\%$).
