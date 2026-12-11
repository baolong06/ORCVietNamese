heading('MỞ ĐẦU',1)
body(
 'Trong học phần Trí tuệ nhân tạo, nhóm tìm hiểu hai dạng bài toán có cách giải khá khác nhau. Với bài toán mã đi tuần, luật di chuyển đã biết rõ; khó khăn nằm ở việc chọn một dãy nước đi để thăm hết bàn cờ. Với nhận dạng chữ viết tay, đầu vào chỉ là ảnh và không thể viết một bộ luật đơn giản để đọc mọi kiểu chữ. Hệ thống phải học quan hệ giữa nét bút và văn bản từ những ví dụ có nhãn.',
 'Từ sự khác nhau đó, báo cáo chia thành hai phần. Phần một nghiên cứu đồ thị Hamilton và ứng dụng vào bài toán mã đi tuần, đi từ mô hình đồ thị đến quy tắc chọn nước đi, cài đặt quay lui và kiểm tra hành trình. Phần hai trình bày hệ thống OCR chữ viết tay tiếng Việt, đi từ cách xây dựng dữ liệu đến luồng xử lý ảnh, mô hình nhận dạng và đánh giá kết quả.',
 'Ở cả hai phần, nhóm đặt cùng một yêu cầu khi báo cáo kết quả: phải nói rõ đầu vào là gì, thuật toán xử lý ra sao, điều kiện thử nghiệm nào đã được cố định và kết luận có giới hạn ở đâu. Các kết quả của Pohl (1967) và Nguyen cùng cộng sự (2022) được trình bày như kết quả nghiên cứu tham khảo. Các bảng mang tên kết quả của nhóm được lấy từ chương trình và các lần huấn luyện đã lưu, không ghép hai nguồn thành một phép so sánh đồng điều kiện [1], [10], [13], [14].',
 'Phần OCR đối chiếu năm mô hình: CRNN–BiLSTM, CRNN–BiGRU, ContextHTR, CNN–TCN và HTR–ConvText. Các mô hình học trên cùng dữ liệu và dùng cùng cách giải mã để có thể đối chiếu kết quả. Ứng dụng demo là nơi đưa mô hình vào sử dụng; điểm đánh giá được tính trực tiếp từ bộ nhận dạng, trước bước hỗ trợ ngôn ngữ tùy chọn.'
)

part(1,'Đồ thị Hamilton và ứng dụng bài toán mã đi tuần')
chapter(1,'Bài toán, cơ sở lý thuyết và hướng giải quyết',first=True)
sec(1,'Yêu cầu của bài toán mã đi tuần')
body(
 'Cho một bàn cờ và một ô xuất phát, cần tìm hành trình để quân mã đi qua mỗi ô đúng một lần. Quân mã luôn đi theo luật của cờ vua: chênh hai hàng và một cột, hoặc một hàng và hai cột. Trên bàn 8×8, một hành trình mở hợp lệ gồm 64 ô và 63 nước đi. Nếu yêu cầu hành trình kín, ô cuối còn phải đi được về ô đầu bằng một nước mã [10].',
 'Một nước đi đúng luật chưa chắc là lựa chọn tốt cho toàn bộ hành trình. Quân mã có thể đi qua nhiều ô nhưng dừng lại ở nơi không còn ô chưa thăm để đi tiếp. Bốn ô chưa đi trong ví dụ ở phần thực nghiệm cho thấy khó khăn này: vấn đề không chỉ là kiểm tra từng bước, mà còn phải giữ khả năng đi đến những ô còn lại.',
 'Bài toán được dùng trong báo cáo để nghiên cứu cách biểu diễn trạng thái, tìm kiếm có thứ tự và quay lui. Nó cũng là một ví dụ trực quan của bài toán phủ các vị trí bằng một hành trình không lặp. Những bài toán kiểm tra điểm, lập thứ tự thăm vị trí hoặc trò chơi có thể sử dụng cách mô hình hóa tương tự, nhưng cần bổ sung ràng buộc riêng. Một hành trình Hamilton không mặc nhiên là hành trình ngắn nhất hoặc rẻ nhất.'
)
fig('h-moves.png','Các nước đi hợp lệ của quân mã ở một ô trong bàn 8×8','nhóm minh họa theo luật di chuyển')
sec(2,'Biểu diễn bàn cờ bằng đồ thị')
body(
 'Một đồ thị G = (V, E) gồm tập đỉnh V và tập cạnh E. Trong mô hình bàn cờ, mỗi ô tương ứng một đỉnh; hai đỉnh nối bằng một cạnh nếu quân mã có thể đi giữa hai ô. Đây là đồ thị vô hướng vì một nước mã có thể đi ngược lại. Với ô ở hàng r, cột c trên bàn n×n, nhóm đánh số v = r×n + c, bắt đầu từ 0. Cách đánh số chỉ phục vụ lưu trữ, không làm thay đổi luật đi [10], [11].',
 'Đường đi Hamilton đi qua mỗi đỉnh đúng một lần. Chu trình Hamilton có thêm cạnh nối đỉnh cuối với đỉnh đầu. Với mã đi tuần, hai khái niệm tương ứng hành trình mở và hành trình kín. Cần phân biệt với bài toán Euler: Euler yêu cầu đi qua các cạnh, còn Hamilton yêu cầu thăm các đỉnh. Việc một đồ thị có đường đi Euler không cho biết nó có đường đi Hamilton hay không.',
 'Các ô ở góc bàn cờ có ít nước đi hơn các ô ở giữa. Trên bàn 8×8, bậc ban đầu của một đỉnh nằm trong khoảng từ 2 đến 8, và đồ thị có 168 cạnh vô hướng. Khi cộng bậc của mọi đỉnh, mỗi cạnh được đếm hai lần nên tổng là 336. Trong quá trình tìm kiếm, điều quan trọng hơn là số hàng xóm chưa thăm, vì các ô đã đi không thể sử dụng lại [10], [13].'
)
tbl(['Đặc điểm','Đường đi Hamilton','Chu trình Hamilton'],[
 ['Ô được thăm','Mỗi ô đúng một lần','Mỗi ô đúng một lần'],
 ['Số bước trên bàn 8×8','63','64, kể cả bước trở về'],
 ['Điều kiện ở cuối','Đã thăm đủ 64 ô','Đã thăm đủ và nối được về ô đầu']
],'Hai dạng yêu cầu của bài toán mã đi tuần','tổng hợp từ [10], [11]',[4.2,5.65,5.65])
sec(3,'Điều kiện cần và những trường hợp không có lời giải')
body(
 'Trước khi tìm kiếm, có thể dùng cấu trúc đồ thị để nhận ra một số trường hợp bất khả thi. Bàn 3×3 có ô giữa không nối cạnh với ô nào, nên không thể có hành trình đi qua toàn bộ chín ô. Hình 1.2 biểu diễn cùng bàn cờ ở hai dạng để làm rõ rằng trở ngại này đến từ luật di chuyển, không phải do chương trình chọn nhầm một nhánh [10].',
 'Một nước mã luôn đổi màu ô cờ. Vì vậy, trên bàn có số ô lẻ, màu xuất hiện nhiều hơn phải là màu của cả ô đầu và ô cuối của một hành trình mở đầy đủ. Bàn 5×5 có 13 ô một màu và 12 ô màu kia, nên bắt đầu từ màu ít hơn không thể phủ đủ bàn. Đây mới là điều kiện cần; thỏa điều kiện màu chưa tự động chứng minh rằng một đường đi cụ thể tồn tại.',
 'Trong chương trình có giới hạn tìm kiếm, cũng phải phân biệt “đã duyệt hết mà không có lời giải” với “chưa tìm được trước khi chạm giới hạn”. Trường hợp thứ nhất có thể kết luận theo phạm vi đồ thị và yêu cầu đã cho; trường hợp thứ hai chỉ phản ánh giới hạn tài nguyên của lần chạy. Sự phân biệt này được giữ trong các bảng kết quả của nhóm.'
)
fig('h-graph3.png','Bàn 3×3 và đồ thị tương ứng với đỉnh giữa cô lập','nhóm dựng từ danh sách cạnh; đối chiếu [10]')
sec(4,'Tìm kiếm theo chiều sâu và quay lui')
body(
 'Một cách giải cơ bản là tìm kiếm theo chiều sâu, viết tắt DFS. Từ ô hiện tại, chương trình lần lượt thử các ô kề chưa thăm. Mỗi khi chọn một ô, chương trình đánh dấu ô đó và thêm vào hành trình. Nếu nhánh không đi đến lời giải, chương trình bỏ lựa chọn cuối, khôi phục trạng thái rồi thử ô khác. Thao tác khôi phục đó là quay lui.',
 'Trạng thái tìm kiếm phải chứa vị trí hiện tại, tập ô đã thăm và thứ tự hành trình. Chỉ nhớ ô hiện tại là chưa đủ: hai lần đứng trên cùng một ô nhưng đã đi qua hai tập ô khác nhau sẽ có những lựa chọn tiếp theo khác nhau. Mảng đánh dấu giúp kiểm tra một ô đã đi trong thời gian hằng số, còn danh sách hành trình dùng để truy lại lời giải và thực hiện thao tác thêm hoặc bỏ ô cuối.',
 'DFS có thể phải thử rất nhiều nhánh. Nếu chỉ xét cận thô tối đa tám lựa chọn mỗi bước, số chuỗi có thể tăng theo dạng 8^(|V|−1), dù các ràng buộc không lặp làm số nhánh thực tế ít hơn. Giới hạn tìm kiếm vì thế rất dễ bị chạm khi thứ tự thử ô không phù hợp. Nhóm cần một quy tắc để ưu tiên những lựa chọn có triển vọng hơn, trong khi vẫn giữ khả năng quay lui.'
)
sec(5,'Quy tắc Warnsdorff và cách xét thêm một bước của Pohl')
body(
 'Warnsdorff ưu tiên đi vào ô có ít đường đi tiếp nhất trong số những ô đang có thể chọn. Gọi U là tập ô chưa thăm và N(v) là tập ô kề v, bậc còn lại của v được tính bằng dU(v) = |N(v) ∩ U|. Quy tắc chọn ứng viên có dU nhỏ nhất. Lý do trực quan là các ô ít lối ra dễ bị cô lập nếu bị bỏ lại quá lâu [10].',
 'Khi hai ứng viên bằng bậc, quy tắc đơn giản phải dùng thêm thứ tự ưu tiên. Pohl đề xuất tính tổng số nước đi ở mức tiếp theo cho mỗi lựa chọn đang hòa và ưu tiên tổng nhỏ nhất. Báo cáo sử dụng cách hiểu cục bộ này để minh họa; nó không biến heuristic thành bảo đảm giải được mọi đồ thị. Bài báo cũng thảo luận những đồ thị tổng quát mà quy tắc có thể thất bại [10].'
)
formula('dU(v) = |N(v) ∩ U|;  v* = arg min dU(v)')
body(
 'Ở ví dụ sau khi đã đi qua ô 0 và đang ở ô 17, hai ô 2 và 32 đều có bậc còn lại bằng 3. Nhóm tính tổng ở bước kế tiếp lần lượt là 14 và 17, nên theo cách xét này sẽ chọn ô 2. Những con số là phép tính trên bàn cờ của nhóm, không phải bảng kết quả được chép từ bài báo. Chương trình dùng để đo trong phần thực nghiệm không cài nguyên vẹn phép phá hòa của Pohl; nó giữ thứ tự cố định khi hòa và dùng DFS để thử lại khi cần.'
)
fig('h-tie.png','Ví dụ hai ô cùng bậc và cách xét thêm một bước','nhóm tính trên bàn 8×8 theo mô tả ở [10]')
sec(6,'Hướng giải được chọn trong chương trình')
body(
 'Nhóm đối chiếu ba cách giải: DFS theo thứ tự nước đi cố định; Warnsdorff tham lam chỉ chọn một ô ở mỗi bước; và DFS sắp xếp ứng viên theo Warnsdorff. Cách cuối kết hợp ưu tiên ô ít lối đi với khả năng quay lui. Nó giữ được sự đơn giản của cấu trúc tìm kiếm và cho phép xem lại nguyên nhân của những trường hợp tham lam bị mắc kẹt.',
 'Sắp xếp ứng viên chỉ đổi thứ tự thử, không làm một nước đi sai trở thành đúng. Mọi kết quả thành công vẫn phải qua cùng một hàm kiểm tra hành trình. Với đồ thị nước mã có bậc không quá 8, việc đếm bậc và sắp xếp ở mỗi bước khá nhỏ; chi phí lớn khi có nhiều nhánh phải thử lại. Bộ nhớ gồm danh sách kề và trạng thái tìm kiếm có độ lớn theo O(|V| + |E|), trong đó độ sâu đệ quy tối đa là số ô.'
)

chapter(2,'Dữ liệu thử nghiệm và luồng hoạt động của chương trình')
sec(1,'Các trường hợp đầu vào')
body(
 'Bài toán mã đi tuần không có tập huấn luyện và nhãn như học máy. Dữ liệu đầu vào ở đây là cấu hình bàn cờ, ô xuất phát và yêu cầu hành trình mở hay kín. Từ cấu hình đó, chương trình sinh đồ thị theo luật nước mã. Nhóm sử dụng bàn vuông 5×5, 6×6 và 8×8 để quan sát ảnh hưởng của kích thước và vị trí bắt đầu [13].',
 'Với mỗi kích thước, nhóm thử mọi ô xuất phát. Tổng số trường hợp là 25 + 36 + 64 = 125. Ba cách giải được chạy trên cùng danh sách trường hợp và mỗi trường hợp lặp ba lần, tạo 1.125 lượt giải chính. Bộ thử nghiệm này được sinh có quy tắc nên có thể dựng lại từ kích thước bàn cờ, không phụ thuộc một tệp dữ liệu gán nhãn riêng.'
)
tbl(['Bàn cờ','Số đỉnh','Số cạnh vô hướng','Số ô xuất phát'],[[str(n)+'×'+str(n),n*n,sum(map(len,__import__('runpy').run_path(str(PROJECT/'output/hamilton-slides-20261209/knight_tour.py'))['graph'](n,n)))//2,n*n] for n in [5,6,8]],'Các cấu hình trong bộ thử nghiệm của nhóm','kết quả chương trình [13]',[3.1,3.4,4.8,4.2])
sec(2,'Biểu diễn bàn cờ, trạng thái và kết quả')
body(
 'Với bàn 8×8, các ô được đánh số từ 0 đến 63 theo hàng. Hai phép đổi là r = v // 8 và c = v mod 8. Chương trình xét tám độ lệch có thể có của quân mã, loại những vị trí nằm ngoài bàn rồi lưu các đỉnh hợp lệ vào danh sách kề. Từ ô 0 chỉ có thể đến ô 17 và ô 10 theo thứ tự nước đi đang sử dụng.',
 'Trong lúc giải, mảng visited biểu thị các ô đã thăm, path lưu thứ tự đi và biến nodes đếm số nút tìm kiếm đã mở. Khi quay lui, việc xóa ô khỏi path phải đi cùng bỏ đánh dấu trong visited. Nếu chỉ sửa một trong hai, chương trình có thể bỏ sót nhánh hoặc chấp nhận một hành trình sai.',
 'Kết quả trả về gồm trạng thái, hành trình nếu tìm được, số nút và số lần quay lui. Thời gian được đo bên ngoài hàm giải. Các trạng thái chính là tìm thấy, tham lam vào ngõ cụt, duyệt hết khả năng và chạm giới hạn. Việc giữ các trạng thái riêng giúp giải thích được kết quả thay vì gom mọi trường hợp không thành công vào một nhãn “vô nghiệm”.'
)
tbl(['Thành phần','Ý nghĩa','Cách sử dụng'],[
 ['Danh sách kề','Các ô có thể đến bằng một nước mã','Được sinh một lần cho mỗi bàn'],
 ['visited','Ô đã xuất hiện trong hành trình','Đánh dấu khi đi, bỏ dấu khi quay lui'],
 ['path','Thứ tự các ô đã đi','Lưu lời giải và khôi phục nhánh'],
 ['nodes, backtracks','Số nút đã xét, số lần quay lui','Đánh giá lượng tìm kiếm'],
 ['Trạng thái dừng','Tìm thấy, ngõ cụt, duyệt hết hoặc giới hạn','Diễn giải kết quả đúng phạm vi']
],'Thông tin chương trình lưu khi tìm kiếm','mã nguồn nhóm [13]',[3.6,5.9,6])
sec(3,'Luồng từ bàn cờ đến hành trình')
body(
 'Chương trình bắt đầu bằng kiểm tra kích thước và ô xuất phát, sau đó sinh danh sách kề. Ô đầu tiên được đánh dấu đã đi và đặt vào path. Ở mỗi bước, chương trình lấy các ô kề chưa thăm. Với DFS cố định, thứ tự không thay đổi; với Warnsdorff, ứng viên được xếp tăng dần theo số đường đi tiếp.',
 'Sau khi chọn một ứng viên, chương trình cập nhật trạng thái rồi tiếp tục. Nếu đã đi đủ số ô, nó kiểm tra điều kiện cuối. Nếu còn ô chưa đi nhưng không có ứng viên, bản tham lam dừng; bản quay lui phục hồi nước đi trước và thử ứng viên kế tiếp. Bộ đếm nút được kiểm tra trước khi mở nhánh mới để tuân thủ giới hạn.',
 'Ở cuối luồng, hàm kiểm tra xác nhận đúng số ô, không có ô lặp, bắt đầu tại ô yêu cầu và mọi cặp liên tiếp đúng nước mã. Với hành trình kín, kiểm tra thêm cạnh từ ô cuối về ô đầu. Một hình bàn cờ đánh số đẹp mắt chỉ là cách hiển thị; phép kiểm tra này mới là căn cứ xác nhận lời giải.'
)
fig('h-flow.png','Luồng tìm kiếm có thứ tự và quay lui','nhóm xây dựng từ chương trình [13]')
sec(4,'Giả mã quay lui kết hợp Warnsdorff')
body('Đoạn giả mã sau mô tả phần cốt lõi. Biến N là số ô, current là ô hiện tại. Hàm degree_unvisited chỉ đếm hàng xóm chưa thăm. Trong cài đặt có giới hạn, trạng thái chạm giới hạn được truyền riêng ra ngoài thay vì xem là một nhánh đã duyệt hết.')
code([
 'search(current):',
 '    if length(path) == N:',
 '        if closed and start not in adjacency[current]:',
 '            return EXHAUSTED',
 '        return FOUND',
 '    candidates = unvisited neighbors of current',
 '    sort candidates by degree_unvisited(v)',
 '    for v in candidates:',
 '        if nodes >= budget: return LIMIT_REACHED',
 '        visited[v] = True; path.append(v); nodes += 1',
 '        status = search(v)',
 '        if status == FOUND: return FOUND',
 '        if status == LIMIT_REACHED: return LIMIT_REACHED',
 '        path.pop(); visited[v] = False',
 '        backtracks += 1',
 '    return EXHAUSTED'
])
body(
 'Trong trường hợp hòa bậc, chương trình giữ thứ tự ban đầu của danh sách nước đi. Vì vậy, cùng một bàn cờ, ô xuất phát và giới hạn sẽ tạo cùng thứ tự thử. Cách cố định thứ tự giúp tái lập kết quả. Nó cũng làm rõ khác biệt với nghiên cứu của Pohl: nhóm đang đánh giá tác dụng của thứ tự Warnsdorff đi cùng quay lui, không đánh giá lại đầy đủ thuật toán phá hòa hai mức của tác giả.',
 'Với bản tham lam, danh sách sau sắp xếp chỉ lấy phần tử đầu. Nó không có thao tác quay lui nên có thể rất nhanh nhưng bị kẹt. Với bản DFS cố định, chương trình vẫn có quay lui nhưng không dùng bậc để ưu tiên. So sánh ba bản trên cùng trường hợp giúp tách hai ý tưởng: lựa chọn nhánh có hướng và khả năng phục hồi khi nhánh không thành công.'
)
sec(5,'Ví dụ hành trình và kiểm tra tính đúng')
body(
 'Một ví dụ riêng trên bàn 8×8 được chạy với yêu cầu hành trình kín, bắt đầu từ ô 0 và giới hạn 200.000 nút. Chương trình tìm được hành trình sau khi xét 117 nút và quay lui 53 lần. Đây là ví dụ bổ sung để quan sát quay lui; nó không thuộc phép đo 64 ô xuất phát của hành trình mở trong bảng so sánh chính [13].',
 'Các số từ 1 đến 64 trong Hình 2.2 biểu thị thứ tự quân mã đi qua các ô. Để kiểm tra, có thể lấy ô mang số 1, tìm ô số 2 rồi tiếp tục đến 64 và đối chiếu luật chênh hàng/cột. Với yêu cầu kín, phải kiểm tra thêm từ số 64 về số 1. Việc trình bày cả hình và điều kiện kiểm tra giúp người đọc tự xem lại một lời giải cụ thể.'
)
fig('h-tour.png','Hành trình kín tìm được từ ô 0 trên bàn 8×8','thử nghiệm bổ sung của nhóm [13]')
sec(6,'Cách đo thời gian và lượng tìm kiếm')
body(
 'Nhóm ghi số nút đã xét, số lần quay lui, trạng thái dừng và thời gian của hàm giải. Thời gian không bao gồm dựng đồ thị và vẽ hình. Mỗi trường hợp được lặp ba lần; nhóm lấy trung vị của ba lần rồi tổng hợp trung vị theo các ô xuất phát. Điều này giảm ảnh hưởng của một lần đo bất thường, nhưng chưa thay thế việc đánh giá trên nhiều máy hoặc nhiều điều kiện tải.',
 'Hai bản DFS dùng giới hạn 20.000 nút trong bộ so sánh chính. Với những trường hợp chạm giới hạn, thời gian ghi nhận là thời gian tới lúc dừng, không phải thời gian để tìm ra lời giải. Do đó phải đọc tỷ lệ tìm được cùng thời gian và số nút. Một phương pháp dừng sớm vì bị kẹt không thể được gọi là tốt hơn chỉ vì có thời gian ngắn.'
)

chapter(3,'Kết quả nghiên cứu, thực nghiệm và đánh giá bài toán mã đi tuần')
sec(1,'Thiết lập trong nghiên cứu của Pohl')
body(
 'Pohl công bố công trình “A method for finding Hamilton paths and Knight’s tours” trên Communications of the ACM năm 1967. Tác giả triển khai trên máy B5500 bằng extended ALGOL, thử quy tắc Warnsdorff từ mọi ô của bàn 8×8 dưới năm thứ tự nước đi cố định. Khi bằng bậc, lựa chọn theo thứ tự có thể dẫn đến các kết quả khác nhau [10].',
 'Tác giả ghi nhận tổng cộng 12 lần thất bại trong các phép thử đó, với trung vị ba thất bại cho một thứ tự nước đi. Sau khi bổ sung bước xét tổng số lối đi ở mức kế tiếp để phá hòa, chương trình tìm được hành trình từ mọi ô trên bàn 8×8 trong các thí nghiệm được báo cáo. Tác giả còn tạo được lời giải cho bàn 20×20 và 40×40.',
 'Kết quả của bài báo được xem như bằng chứng thực nghiệm cho cách ưu tiên và xử lý hòa. Bài báo có thảo luận phản ví dụ khi áp dụng vào đồ thị tổng quát, nên không nên diễn giải kết quả trên bàn cờ thành một định lý rằng mọi đồ thị có đường đi Hamilton đều được heuristic tìm ra. Báo cáo cũng không đem thời gian trên B5500 so trực tiếp với thời gian Python trên máy hiện nay.'
)
tbl(['Nội dung trong bài báo','Kết quả tác giả báo cáo'],[
 ['Warnsdorff với 5 thứ tự nước đi','12 lần thất bại tổng cộng khi thử mọi ô 8×8'],
 ['Xét thêm một mức khi hòa','Tìm được hành trình từ mọi ô trên bàn 8×8'],
 ['Bàn lớn hơn','Tìm được lời giải cho 20×20 và 40×40'],
 ['Phạm vi kết luận','Kết quả thực nghiệm, không bảo đảm cho mọi đồ thị']
],'Tóm tắt kết quả của Pohl','[10]',[6.3,9.2])
sec(2,'Kết quả chương trình của nhóm trên ba kích thước bàn cờ')
body(
 'Bảng 3.2 trình bày số trường hợp tìm được lời giải và số trường hợp chạm giới hạn. Tất cả dùng hành trình mở. Với Warnsdorff tham lam, các trường hợp không thành công là vào ngõ cụt; bản này không thử lại. Với hai bản DFS, phần lớn trường hợp chưa thành công ở bàn nhỏ trong phép đo này là chạm giới hạn, không phải đã duyệt hết để chứng minh không có lời giải [13].'
)
hr=[]
for n in [5,6,8]:
 for a,label in [('dfs','DFS cố định'),('greedy','Warnsdorff'),('ordered','Warnsdorff + quay lui')]:
  r=next(x for x in H['original_experiment']['summary'] if x['board']==n and x['algorithm']==a)
  hr.append([f'{n}×{n}',label,f"{r['found']}/{r['cases']}",r['budget'],r['dead_end']])
tbl(['Bàn','Cách giải','Tìm được','Chạm giới hạn','Ngõ cụt tham lam'],hr,'Số trường hợp theo trạng thái dừng','chương trình nhóm [13]',[1.6,5.0,2.4,3.2,3.3])
fig('h-success.png','Tỷ lệ tìm được hành trình trong giới hạn của từng cách giải','nhóm tổng hợp từ [13]')
body(
 'Ở bàn 5×5, cách kết hợp tìm được 13 trong 25 ô xuất phát. Con số này phù hợp với điều kiện màu: chỉ 13 ô thuộc màu chiếm đa số mới có thể là ô đầu của hành trình mở đầy đủ. Tuy nhiên, chương trình có giới hạn chưa tự chứng minh vô nghiệm cho mọi trường hợp còn lại; kết luận về màu đến từ lập luận đồ thị, không đến từ việc chương trình chạm giới hạn.',
 'Ở bàn 6×6, Warnsdorff tìm được 35 trên 36 trường hợp, còn cách kết hợp tìm được 36 trên 36. Trên bàn 8×8, hai con số tương ứng là 63 trên 64 và 64 trên 64. Các trường hợp này cho thấy ưu tiên theo bậc rất hiệu quả trên bộ thử, và quay lui giúp xử lý những lựa chọn tham lam chưa thành công. Kết quả chưa nói rằng giới hạn hiện tại sẽ đủ cho mọi kích thước khác.'
)
sec(3,'Phân tích riêng bàn cờ 8×8')
rows=[]
for a,label in [('dfs','DFS cố định'),('greedy','Warnsdorff'),('ordered','Warnsdorff + quay lui')]:
 r=next(x for x in H['original_experiment']['summary'] if x['board']==8 and x['algorithm']==a)
 rows.append([label,f"{r['found']}/64",f"{r['median_nodes']:,.0f}".replace(',','.'),f"{r['median_ms']:.3f}".replace('.',',')])
tbl(['Cách giải','Tìm được','Số nút trung vị','Thời gian trung vị (ms)'],rows,'Kết quả hành trình mở trên bàn 8×8','[13], thời gian chỉ tính hàm giải',[5.4,2.4,3.6,4.1])
body(
 'DFS cố định không tìm được lời giải trong 64 trường hợp trước khi mở đủ 20.000 nút. Vì vậy, khoảng 11,982 ms trong bảng là thời gian đi tới ngưỡng cắt, không phải thời gian giải xong. Không thể dùng kết quả này để nói bàn 8×8 không có lời giải hoặc DFS về lý thuyết không thể giải.',
 'Warnsdorff tham lam thường hoàn tất chỉ với 64 nút vì không phải thử lại, nhưng có một ô xuất phát dẫn đến hành trình dừng ở 60 ô. Bản kết hợp cũng có trung vị 64 nút, nghĩa là phần lớn trường hợp không cần nhiều quay lui. Trung vị không mô tả hết trường hợp khó, nên việc lưu từng hành trình và trạng thái dừng vẫn cần thiết.',
 'Thời gian khoảng 0,186 và 0,192 ms gần nhau ở mức trung vị. Với phép đo nhỏ và một môi trường Python, chênh lệch này không phải căn cứ để kết luận một cách có ưu thế thời gian ổn định trên mọi hệ thống. Điểm đáng chú ý của bản kết hợp trong bộ thử này là giải được trường hợp tham lam còn bỏ sót với lượng tìm kiếm vẫn thấp.'
)
sec(4,'Đối chiếu với bài báo và giới hạn của phép so sánh')
body(
 'Cả nghiên cứu của Pohl và chương trình nhóm đều dùng ý tưởng ưu tiên ô còn ít lối đi. Tuy nhiên, Pohl tập trung vào cách phá hòa bằng một mức nhìn trước; chương trình nhóm tập trung vào việc sắp nhánh theo bậc và giữ quay lui. Hai hệ thống khác ngôn ngữ, máy tính, thứ tự nước đi và tiêu chí thí nghiệm. Do đó, cùng có kết quả thành công từ mọi ô 8×8 không có nghĩa hai thuật toán là một hay nhóm đã vượt bài báo.',
 'Nhóm chưa đo nhiều biến thể thứ tự nước đi, chưa khảo sát bàn hình chữ nhật, bàn khuyết ô hoặc đồ thị tổng quát. Cách mở rộng hợp lý là cài trực tiếp phép phá hòa của Pohl như một cấu hình riêng, giữ cùng bộ đầu vào và so số nút, số lần quay lui, tỷ lệ thành công dưới các giới hạn giống nhau. Những trường hợp mở và kín cũng phải được báo riêng.'
)
sec(5,'Ứng dụng và kết luận phần một')
body(
 'Chương trình giúp minh họa trực quan quá trình tìm kiếm: người học có thể xem thứ tự ô được thăm, chỗ bị kẹt và quá trình thử lại. Mô hình đồ thị cũng có thể làm điểm xuất phát khi cần lập thứ tự thăm các vị trí mà không lặp, miễn là luật nối cạnh và yêu cầu thực tế được mô tả rõ. Các bài toán có chi phí hoặc cần đường ngắn nhất phải có mục tiêu tối ưu bổ sung.',
 'Kết quả phần một cho thấy cách biểu diễn và thứ tự thử có ảnh hưởng lớn đến lượng tìm kiếm. Warnsdorff làm giảm số nhánh phải xét trên bộ thử, còn quay lui giúp khôi phục lựa chọn trước đó. Bài học quan trọng là tách tính hợp lệ của lời giải khỏi tốc độ tìm được, và tách việc chưa tìm ra trong giới hạn khỏi việc chứng minh không tồn tại lời giải.'
)

part(2,'Ứng dụng thuật toán học máy OCR nhận dạng chữ viết tay tiếng Việt')
chapter(4,'Bài toán nhận dạng và bộ dữ liệu sử dụng',first=True)
sec(1,'Vấn đề cần giải quyết và phạm vi ứng dụng')
body(
 'OCR là viết tắt của Optical Character Recognition, thường gọi là nhận dạng ký tự quang học. Với chữ viết tay, thuật ngữ HTR nhấn mạnh đầu vào là nét viết của người thật, có thay đổi về hình dạng, khoảng cách và độ nghiêng. Trong phần này, hệ thống nhận ảnh đã viết xong và trả về văn bản tiếng Việt có thể sao chép, lưu và tìm kiếm. Đây là nhận dạng ngoại tuyến, khác với việc đọc trực tiếp tọa độ bút khi người dùng đang viết [1].',
 'Đầu vào của nhóm gồm ảnh một từ, một dòng hoặc một đoạn văn. Đầu ra là chuỗi Unicode giữ nguyên nội dung trong ảnh, bao gồm dấu tiếng Việt, chữ số, dấu câu và khoảng trắng. Độ dài đầu ra thay đổi theo ảnh. Khi huấn luyện, mỗi ảnh có văn bản chuẩn tương ứng; không có nhãn vị trí từng ký tự.',
 'Các ứng dụng phù hợp là số hóa ghi chép, hỗ trợ nhập lại nội dung viết tay và tạo môi trường so sánh mô hình. Phạm vi thực nghiệm chưa bao gồm trang nhiều cột, bảng biểu, công thức toán hoặc ảnh điện thoại có mọi dạng bóng và phối cảnh. Người sử dụng vẫn cần đọc lại những nội dung quan trọng, nhất là tên riêng, số liệu và dấu tiếng Việt.'
)
sec(2,'Vì sao chữ viết tay tiếng Việt dễ bị nhận sai?')
body(
 'Một chữ có thể khác chữ khác chỉ ở dấu nhỏ phía trên hoặc phía dưới. Khi viết nhanh, dấu thanh có thể chạm nét chữ, bị kéo dài hoặc nằm lệch. Những chữ có hình dạng gần nhau, các nét nối và khoảng trắng không đều càng làm việc tách thông tin thị giác khó hơn. Bài UIT-HWDB phân tích đây là một trở ngại riêng của tiếng Việt, bên cạnh sự thay đổi phong cách giữa người viết [1].',
 'Ví dụ “cậu bé” bị mô hình đọc thành “cậu bế” cho thấy câu đầu ra có thể vẫn dễ hiểu nhưng sai với nội dung gốc. Vì vậy, mục tiêu của đề tài là chép đúng chữ, không phải tạo một câu trôi chảy hơn bằng từ đồng nghĩa. Những bước chuẩn hóa làm mất dấu hoặc tự sửa nội dung theo cảm giác hợp lý đều có nguy cơ làm sai yêu cầu bài toán.'
)
fig('error.png','Một dòng trong tập kiểm tra có nét nối và dấu nhỏ','UIT-HWDB, ví dụ nhóm sử dụng trong đánh giá',maxheight=3)
body('Văn bản chuẩn của ảnh là “cậu bé năm xưa, với bao nghị lực và quyết tâm, đã chiến thắng”. Mô hình CRNN–BiLSTM dự đoán “cậu bế năm xưa, với bao nghị lực và quyết tâm, đã chiến thắng”. Phần thực nghiệm sẽ phân tích ví dụ này cùng chỉ số trên toàn tập, thay vì xem một ví dụ đúng hoặc sai là đại diện cho mọi ảnh.')
sec(3,'Giải pháp tạo dữ liệu trong nghiên cứu UIT-HWDB')
body(
 'Nguyen, Vo và Nguyen đề xuất phương pháp Transferring để xây dựng ảnh chữ viết tay tiếng Việt từ dữ liệu bút trực tuyến. Mục đích là giữ phong cách viết tự nhiên, đồng thời bổ sung biến thiên cường độ nét và nền để ảnh tổng hợp không chỉ có nét đen trên nền trắng. Đóng góp chính của bài báo là phương pháp tạo dữ liệu và bộ chuẩn đánh giá, không phải giới thiệu riêng một kiến trúc OCR mới [1].',
 'VNOnDB cung cấp chuỗi tọa độ của từng nét viết và văn bản chuẩn tiếng Việt. Tác giả nối các điểm thuộc cùng nét để dựng lại hình chữ. Dùng tọa độ người thật giúp giữ cách tạo nét và sự khác nhau giữa các kiểu viết, thay vì dùng một phông chữ máy tính có hình dạng lặp lại.',
 'IAM cung cấp ảnh chữ viết tay thực để phân tích cường độ của miền nét và miền nền. Các giá trị được xét trên miền hữu hạn, chuẩn hóa về [0,1] và xấp xỉ bằng phân phối Beta. Từ các cặp tham số đã ước lượng, phương pháp lấy mẫu cường độ rồi đưa về thang 0–255 để tạo ảnh. Trong báo cáo, “màu” ở bước này được hiểu là cường độ của ảnh nét/nền, không phải một hệ thống tái tạo đầy đủ vật liệu giấy hay ánh sáng.'
)
formula('p(x; α, β) = x^(α−1) (1−x)^(β−1) / B(α, β),  0 < x < 1')
body(
 'Hai tham số α và β điều chỉnh hình dạng phân phối Beta. Với miền [0,1], phương pháp có thể biểu diễn nhiều dạng phân bố lệch và tập trung khác nhau. Mẫu cường độ được nhân với 255 trước khi gán trở lại ảnh. Báo cáo trình bày ý nghĩa của bước lấy mẫu, không tự đặt các cặp α, β mới rồi xem đó là cấu hình tác giả đã dùng.',
 'Văn bản chuẩn được kế thừa từ VNOnDB. Tác giả kiểm tra và sửa những nhãn không đúng trong quá trình tạo ảnh. Như vậy, luồng dựng ảnh và luồng kiểm tra nhãn phải đi cùng nhau để cuối cùng tạo cặp ảnh–văn bản. Nhóm sử dụng bộ dữ liệu đã phát hành trong đề tài này, không nhận là đã tự thu thập hay tự dựng lại toàn bộ UIT-HWDB.'
)
fig('o-transfer.png','Quá trình tạo UIT-HWDB từ nét viết, cường độ ảnh và nhãn','nhóm vẽ lại theo mục IV của [1]')
sec(4,'Các mức ảnh và số lượng dữ liệu')
body(
 'Bài báo năm 2022 nêu hai phần dùng để đánh giá là 110.745 ảnh từ và 7.273 ảnh dòng. Kho dữ liệu phát hành có thêm ảnh đoạn; bản dữ liệu nhóm sử dụng có 1.144 ảnh đoạn, tổng cộng 119.162 ảnh. Cần phân biệt số liệu công bố trong bài báo với số liệu ở phiên bản dữ liệu dùng trong đề tài, đặc biệt khi đọc bảng kết quả paragraph [1], [12], [14].',
 'Ảnh từ thường chứa một đơn vị ngắn, ảnh dòng có chuỗi dài hơn, còn ảnh đoạn có nhiều dòng cần đọc theo thứ tự. Ba mức này không có độ khó giống nhau. Một mô hình có thể đọc dòng khá tốt nhưng vẫn kém ở các từ đứng riêng, vì từ ngắn cung cấp ít ngữ cảnh và chịu ảnh hưởng mạnh của một dấu bị nhầm.'
)
S=E['summary']
tbl(['Loại ảnh','Huấn luyện','Kiểm định','Kiểm tra','Tổng'],[[lab]+[f"{S['split_counts'][q][k]:,}".replace(',','.') for q in ['train','val','test']]+[f"{S['total_by_kind'][k]:,}".replace(',','.')] for k,lab in [('word','Từ'),('line','Dòng'),('paragraph','Đoạn')]],'Số lượng ảnh trong cách chia dữ liệu của nhóm','[14]',[3.0,3.1,3.1,3.1,3.2])
body(
 'Trong báo cáo, sử dụng đủ dữ liệu nghĩa là tất cả ảnh được tính vào một trong ba tập, không có nghĩa đưa ảnh kiểm tra vào cập nhật trọng số. Tập huấn luyện dùng để học tham số. Tập kiểm định dùng để theo dõi và chọn trọng số tốt nhất. Tập kiểm tra chỉ dùng để báo cáo kết quả sau khi đã chọn mô hình.'
)
fig(PROJECT/'output/report-ocr-12424tn/assets/split_ratio.png','Tỷ lệ chia huấn luyện, kiểm định và kiểm tra ở ba mức ảnh','nhóm tổng hợp từ [14]')
sec(5,'Chia theo nhóm nguồn và hạn chế trùng nội dung')
body(
 'Các ảnh từ và dòng có thể được cắt từ cùng một đoạn hoặc tài liệu. Nếu chia từng ảnh ngẫu nhiên, nội dung của một ảnh kiểm tra có thể xuất hiện trong ảnh huấn luyện ở mức cắt khác. Nhóm dùng một cách nhóm nguồn chung cho cả ảnh từ, dòng và đoạn; các ảnh thuộc cùng nhóm được đặt trong cùng một tập [14].',
 'Sau quá trình nhóm, dữ liệu có 70 nhóm huấn luyện, 8 nhóm kiểm định và 5 nhóm kiểm tra. Những nhóm liên quan tới dữ liệu kiểm tra gốc được giữ ở phía kiểm tra. Đây là nhóm nguồn tài liệu, không phải danh sách người viết đã được xác minh độc lập. Vì vậy, cách chia giảm rủi ro trùng nội dung nhưng chưa chứng minh mô hình đã được kiểm tra trên toàn bộ người viết chưa từng gặp.',
 'Nhóm kiểm tra ảnh có đọc được không, văn bản có rỗng không, ký tự có nằm trong bảng mã và ảnh trùng có xuất hiện ở nhiều tập không. Các phép kiểm tra cấu trúc không thay thế việc con người xem từng ảnh để so với nhãn. Nhãn sai còn có thể ảnh hưởng chỉ số, nên báo cáo không khẳng định toàn bộ dữ liệu đã được rà thủ công.'
)
sec(6,'Chuẩn hóa ảnh và nhãn trước khi học')
body(
 'Ảnh được đọc thành ảnh xám. Chương trình tìm dải chứa phần lớn nét chữ và chỉ cắt bớt khoảng trống khi điều kiện an toàn cho phép, nhằm hạn chế bỏ dấu. Sau đó ảnh được đưa về chiều cao 80 điểm ảnh. Chiều rộng ban đầu được tính theo tỷ lệ, làm tròn thành bội số của 4 để phù hợp hệ số giảm chiều ngang của CNN.',
 'Với ảnh mẫu rộng 2048, cao 181, chiều rộng tính theo tỷ lệ là 2048×80/181, khoảng 905,19. Chương trình làm tròn lên 906 rồi lên bội số của 4 là 908. Trong lần chạy minh họa, bước tìm dải không cắt ảnh nên kết quả đúng là 908×80. Chiều cao 80 là cấu hình nhóm sử dụng; nhóm chưa làm thực nghiệm riêng để khẳng định nó tối ưu hơn 64, 96 hoặc 128.',
 'Chiều rộng tối đa là 384 với ảnh từ và 1.536 với ảnh dòng hoặc dải chữ của đoạn. Vì có giới hạn này, ảnh quá dài có thể bị nén theo chiều ngang thay vì giữ chính xác tỷ lệ hình học. Đây là một giới hạn cần xem xét khi phân tích ảnh khó. Giá trị ảnh sau xử lý được đổi bằng công thức 1 − p/127,5, đưa nền sáng gần −1 và nét tối gần 1.',
 'Văn bản được chuẩn hóa Unicode NFC và khoảng trắng liên tiếp. Nhóm giữ chữ hoa, chữ số, dấu câu và dấu tiếng Việt trong phạm vi bảng ký tự gồm 211 ký hiệu. Không loại từ dừng, không rút gọn từ và không đổi từ đồng nghĩa, vì những phép xử lý đó làm thay đổi bản chép cần nhận dạng.'
)

chapter(5,'Thuật toán và luồng nhận dạng OCR')
sec(1,'Luồng tổng quát từ ảnh đến văn bản')
body(
 'Luồng nhận dạng gồm kiểm tra ảnh, tiền xử lý, trích xuất đặc trưng bằng CNN, xử lý chuỗi đặc trưng và giải mã CTC. Với ảnh từ hoặc ảnh dòng, một ảnh đi qua mạng một lần. Với ảnh đoạn, chương trình tách các dải chữ theo ảnh rồi xử lý lần lượt theo thứ tự từ trên xuống dưới. Hình minh họa dưới đây theo một ảnh dòng cụ thể để làm rõ từng kích thước, không chỉ liệt kê tên các lớp.',
 'Ảnh đầu vào là dòng “thành phòng tuyến bảo vệ, kiểm soát và làm chủ vùng biển.”. Sau tiền xử lý, nó có kích thước 908×80. CNN tạo 227 vector, mỗi vector 256 giá trị; BiLSTM xử lý chuỗi này, lớp dự đoán tạo điểm cho 212 khả năng ở mỗi vị trí, và CTC thu lại câu cuối. Văn bản chuẩn chỉ được dùng để chấm điểm sau khi nhận dạng, không đưa vào mạng khi suy luận [14].'
)
fig('input.png','Ảnh dòng dùng để minh họa luồng nhận dạng','UIT-HWDB, mẫu kiểm tra trong [14]',maxheight=3)
fig('o-trace.png','Ảnh mẫu từ kích thước gốc đến chuỗi đặc trưng','nhóm ghi nhận trực tiếp từ CRNN–BiLSTM')
sec(2,'CNN học và rút ra đặc điểm nét chữ')
body(
 'CNN dùng các bộ lọc học được để tìm cấu trúc cục bộ trong ảnh. Những lớp đầu học tổ hợp từ các biến thiên điểm ảnh; những lớp sau kết hợp thành đặc điểm phức tạp hơn. Không nên hiểu rằng nhóm đã gán thủ công mỗi kênh là một dấu hoặc một nét cụ thể. Ý nghĩa hữu ích của các đặc trưng được hình thành trong quá trình giảm lỗi nhận dạng [3].',
 'Mạng cơ sở có năm khối, số kênh lần lượt là 32, 64, 128, 192 và 256. Mỗi khối gồm tích chập 3×3, chuẩn hóa theo nhóm, hàm kích hoạt và gộp cực đại. Hai phép gộp đầu giảm cả chiều cao và chiều rộng; các phép gộp sau chủ yếu giảm chiều cao. Nhờ vậy, chiều ngang vẫn còn đủ dài để biểu diễn chuỗi ký tự.'
)
tbl(['Vị trí','Chiều cao','Chiều rộng','Số kênh'],[['Ảnh xám đầu vào',80,908,1],['Sau khối CNN 1',40,454,32],['Sau khối CNN 2',20,227,64],['Sau khối CNN 3',10,227,128],['Sau khối CNN 4',5,227,192],['Sau khối CNN 5',1,227,256]],'Kích thước dữ liệu của ảnh mẫu qua CNN','cấu trúc mạng và lần chạy minh họa [14]',[5.4,3.3,3.3,3.5])
body(
 'Kết thúc CNN, dữ liệu có 256 kênh, chiều cao 1 và chiều rộng 227. Chương trình bỏ chiều cao đơn vị và đổi thứ tự các trục để được chuỗi 227×256. Số 227 là số vị trí đặc trưng theo chiều ngang, không phải số ký tự trong câu. Số 256 là số giá trị tại mỗi vị trí, không phải kích thước bảng chữ. Hình màu xanh trong sơ đồ là các giá trị đặc trưng thật được đổi màu để quan sát, không phải bản đồ chỉ ra vị trí chính xác của từng ký tự.'
)
sec(3,'BiLSTM và BiGRU kết hợp thông tin theo chuỗi')
body(
 'Một vùng nét chữ riêng lẻ có thể khó phân biệt, trong khi các vùng bên cạnh giúp làm rõ cách đọc. BiLSTM xử lý chuỗi đặc trưng theo cả hai chiều. Một chiều đi từ trái sang phải, chiều còn lại từ phải sang trái; kết quả hai chiều được ghép lại ở từng vị trí. Cách tổ chức CNN kết hợp mạng chuỗi và CTC được tham khảo từ dòng công trình CRNN [3].',
 'CRNN–BiLSTM của nhóm dùng hai tầng LSTM, kích thước ẩn 128 cho mỗi chiều. Vì ghép hai chiều, đầu ra có 256 giá trị ở mỗi vị trí và giữ 227 vị trí của ảnh mẫu. Lớp tuyến tính sau đó ánh xạ 256 giá trị sang 212 điểm dự đoán, gồm 211 ký hiệu và ký hiệu trống CTC. Không có bản chép tham chiếu hay văn bản do API cung cấp trong lượt suy luận này.',
 'BiGRU thay các tầng LSTM bằng GRU hai chiều nhưng giữ cùng chiều đặc trưng và đầu ra CTC. GRU có cơ chế cổng đơn giản hơn, và bản nhóm cài có ít tham số hơn BiLSTM. Số tham số thấp hơn chưa đủ để kết luận thời gian chạy thấp hơn trong mọi điều kiện; báo cáo dùng nó để mô tả cấu trúc, còn đánh giá độ trễ cần phép đo riêng.'
)
sec(4,'CTC học căn chỉnh và giải mã chuỗi ký tự')
body(
 'CTC cho phép học khi chỉ biết ảnh và chuỗi nhãn mà không biết ký tự nào nằm ở vị trí ảnh nào. Tại mỗi bước đặc trưng, mạng tạo một phân phối trên các ký hiệu và blank. Một chuỗi nhãn có thể nhận được từ nhiều đường dự đoán khác nhau sau khi gộp lặp và bỏ blank. Khi huấn luyện, xác suất của nhãn là tổng trên những đường phù hợp, và hàm mất mát là âm log của tổng đó [2].'
)
formula('LCTC = −log ∑π: B(π)=y Pθ(π | I)')
body(
 'Trong công thức, I là ảnh, y là văn bản chuẩn, π là một đường dự đoán theo các vị trí, còn B là phép gộp CTC. Chương trình phải có đủ số bước cho nhãn, đặc biệt khi nhãn có ký tự lặp. Việc kiểm tra điều kiện đó không đồng nghĩa với dùng nhãn để kéo giãn ảnh trong lúc suy luận; chiều rộng ảnh nhận dạng vẫn được xác định từ ảnh.',
 'Khi đánh giá, nhóm dùng greedy CTC: lấy ký hiệu có điểm lớn nhất ở từng vị trí, gộp các ký hiệu giống nhau đứng liền rồi bỏ blank. Với phần đầu dòng minh họa, các nhóm dự đoán thật là t một vị trí, h một vị trí, blank 15 vị trí, à một vị trí, n hai vị trí và h hai vị trí. Sau phép gộp thu được “thành”. Hai ký tự giống nhau có blank ở giữa vẫn có thể được giữ thành hai ký tự.',
 'Greedy CTC là cách giải mã đơn giản và nhất quán giữa các mô hình. Nó không luôn tìm chuỗi có xác suất tổng lớn nhất vì đã chọn từng vị trí riêng. Trong báo cáo, nhóm không thêm từ điển, mô hình ngôn ngữ hay LLM vào điểm kiểm tra; nhờ đó kết quả phản ánh bộ nhận dạng ảnh và cùng một cách giải mã.'
)
fig('o-ctc.png','Ví dụ giải mã phần đầu câu thành từ “thành”','nhóm ghi nhận từ dự đoán của CRNN–BiLSTM; phép gộp theo [2]')
sec(5,'TCN, ContextHTR và mục tiêu ngữ cảnh của ConvText')
body(
 'TCN mô hình hóa chuỗi bằng tích chập một chiều. Các độ giãn 1, 2, 4 và 8 giúp mở rộng vùng thông tin được xem xét mà không phải tăng quá nhiều tầng. Trong bản nhóm cài, bốn khối tích chập có kết nối dư xử lý chuỗi theo hai phía vì toàn bộ ảnh đã có sẵn. Ý tưởng dùng mạng tích chập cho chuỗi được tham khảo từ Bai và cộng sự [4].',
 'ContextHTR giữ BiLSTM, thêm các nhánh dư trong CNN và hai khối self-attention sau mạng chuỗi. Attention tính quan hệ giữa các vị trí bằng các phép chiếu query, key và value, từ đó tổng hợp thông tin trên toàn chuỗi. Mỗi khối của nhóm dùng đặc trưng 256 chiều và bốn head. Đầu vào attention vẫn là vector rút từ ảnh, không phải văn bản người dùng nhập hay lời nhắc gửi một API [5].'
)
formula('Attention(Q, K, V) = softmax(QKᵀ / √dₖ) V')
body(
 'HTR–ConvText sử dụng phần TCN và dự đoán thêm một vector ngữ cảnh 384 chiều từ đặc trưng ảnh. Trong lúc học, vector này được so với mục tiêu ngữ cảnh tạo từ văn bản thuộc tập huấn luyện. Trọng số của mục tiêu phụ là 0,05 trong cấu hình đã chạy. Khi sử dụng, mô hình tự dự đoán ngữ cảnh từ ảnh rồi ghép lại qua cơ chế cổng; nó không cần gọi LLM và không được nhận văn bản chuẩn [14].',
 'Cần phân biệt ngữ cảnh thị giác trong ContextHTR với mục tiêu văn bản phụ của ConvText. Mô hình thứ nhất học từ các quan hệ trong ảnh. Mô hình thứ hai có thêm tín hiệu giám sát do LLM tạo ở lúc huấn luyện. Cả hai vẫn được chấm bằng ảnh và greedy CTC. Phép so sánh TCN với ConvText chưa cô lập tác dụng của riêng LLM, vì số tham số và cấu trúc cũng thay đổi.'
)
tbl(['Mô hình','Thành phần chính','Số tham số'],[[NAMES[m],desc,f"{E['models'][m]['provenance']['parameters']:,}".replace(',','.')] for m,desc in [('crnn_lstm_v1','CNN + BiLSTM 2 tầng, 128 mỗi chiều'),('crnn_gru_v1','CNN + BiGRU 2 tầng, 128 mỗi chiều'),('context_htr_v1','CNN có nhánh dư + BiLSTM + attention'),('cnn_tcn_v1','CNN + 4 khối TCN, độ giãn 1/2/4/8'),('htr_convtext_v1','CNN + TCN + dự đoán ngữ cảnh 384 chiều')]],'Năm kiến trúc được đối chiếu trong báo cáo','cấu hình và số tham số trong [14]',[4,8.0,3.5])
sec(6,'Nhận dạng đoạn văn theo thứ tự dòng')
body(
 'Nếu thu nhỏ cả đoạn nhiều dòng về ảnh cao 80, nét chữ và dấu có thể quá nhỏ, đồng thời trục ngang không còn tương ứng thứ tự đọc. Nhóm dùng phép chiếu lượng mực theo hàng để tìm các dải chữ, chuẩn hóa từng dải rồi nhận dạng theo thứ tự từ trên xuống dưới. Biên tách được tìm từ ảnh, không dùng nhãn để biết dòng nào chứa từ nào [14].',
 'Sau khi chạy mạng trên các dải, chương trình ghép điểm dự đoán theo thứ tự đọc và chèn các vị trí biên gồm blank, dấu cách, blank. Toàn bộ văn bản chuẩn của đoạn được dùng trong một mất mát CTC. Nhờ vậy, các tham số nhận dạng vẫn được cập nhật từ nhãn đầy đủ của đoạn mà không phải tự chia nhãn đoạn thành nhãn từng dòng.',
 'Bước tìm dải là một thuật toán ảnh cố định, chưa phải mạng học bố cục đầu–cuối. Hai dòng quá sát, dấu nhỏ nằm xa nét chính hoặc giấy có nhiễu có thể làm tách sai. Ngoài ra, một số nhãn đoạn quá dài không phù hợp giới hạn kernel CTC GPU đang dùng; nhóm chuyển riêng phép tính CTC đoạn sang CPU và trả đạo hàm về GPU. CNN, mạng chuỗi và cập nhật tham số vẫn dùng GPU, nhưng không phải mọi phép toán đều nằm trên T4.'
)
fig('paragraph-lines.png','Ảnh đoạn và các dải chữ tìm theo lượng mực','nhóm chạy thuật toán tách dải đang dùng trên một ảnh kiểm tra',maxheight=10)
sec(7,'Ảnh có độ rộng khác nhau và ảnh hưởng của phần đệm')
body(
 'Khi xử lý nhiều ảnh trong một lượt, chương trình thêm nền trống ở bên phải để chúng có cùng độ rộng. Phần nền thêm này gọi là padding. Nếu phép chuẩn hóa tính cả padding như ảnh thật, cùng một ảnh có thể cho đặc trưng khác chỉ vì được ghép với ảnh dài hơn. Đây là vấn đề tính nhất quán của phép tính, không phải mô hình chưa biết tiếng Việt.',
 'Nhóm dùng mặt nạ để xác định chiều dài hợp lệ. Trong CNN, Masked GroupNorm chỉ tính thống kê ở vùng ảnh thật. Trong mạng chuỗi và attention, các vị trí ngoài độ dài không được tác động như dữ liệu hợp lệ. Ảnh cũng được ghép theo chiều rộng để giảm lượng đệm không cần thiết.',
 'Sau khi chọn trọng số, chương trình so dự đoán ở batch thông thường với dự đoán từng ảnh riêng. Cả năm mô hình có số khác biệt bằng 0 trong phép kiểm tra đã thực hiện. Điều đó cho thấy suy luận nhất quán theo kiểm tra này; nó không tự chứng minh mô hình nhận dạng chính xác, vì dự đoán nhất quán vẫn có thể sai với nhãn [14].'
)
sec(8,'Lịch huấn luyện và cách chọn trọng số')
body(
 'Năm mô hình được khởi tạo ngẫu nhiên và dùng cùng seed 20261202. Giai đoạn đầu học năm lượt trên toàn bộ ảnh từ của tập huấn luyện. Sau đó mô hình học 60 lượt trên ảnh dòng và đoạn. Ảnh từ cung cấp nhiều ví dụ ký tự và tổ hợp ngắn; giai đoạn sau giúp học chuỗi dài và trình tự đọc đoạn. Lịch giống nhau giúp kiểm soát một phần điều kiện so sánh, nhưng không làm số phép toán hay thời gian GPU của mọi mô hình bằng nhau [14].',
 'Sau mỗi lượt, nhóm tính CER riêng cho ảnh từ, dòng và đoạn trên tập kiểm định. Trọng số dùng để kiểm tra cuối được chọn tại lượt có CER trung bình ba loại thấp nhất trong giai đoạn học dòng/đoạn. Vì vậy, lượt được chọn có thể là 9, 28 hay 55, không bắt buộc là lượt cuối 60. Điểm tập kiểm tra không dùng để quay lại chọn lượt học.',
 'Quá trình chạy được tổ chức trên Kaggle với GPU Tesla T4, lưu trọng số và trạng thái để tiếp tục khi phiên kết thúc. Việc lưu trạng thái có ý nghĩa thực tế vì một lượt học ảnh đoạn có thể tốn nhiều thời gian. Báo cáo chỉ dùng các thực nghiệm đã hoàn tất đủ lịch, không dùng lần chạy ngắn kiểm tra môi trường để đại diện cho kết quả huấn luyện đầy đủ.'
)
fig('o-train.png','Hai giai đoạn học và vị trí sử dụng các tập dữ liệu','nhóm xây dựng theo cấu hình thực nghiệm [14]')
sec(9,'Luồng sử dụng trên ứng dụng demo')
body(
 'Trong demo, người dùng đưa ảnh vào, chọn mô hình rồi nhận văn bản. Backend đọc ảnh, áp dụng đúng phép tiền xử lý tương ứng trọng số và gọi bộ nhận dạng. Kết quả cần hiển thị rõ để người dùng sao chép hoặc đối chiếu lại với ảnh. Việc thay trọng số phải đi cùng bảng ký tự và quy tắc xử lý ảnh, vì dùng nhầm các thành phần có thể làm sai kết quả dù tên mô hình không đổi.',
 'Ứng dụng có thể có bước hỗ trợ ngữ cảnh bằng embedding và API LLM chỉ nhận văn bản cùng các ứng viên OCR. Cơ chế đó khác với mục tiêu phụ của ConvText khi học. Một từ đồng nghĩa không được tự thay cho từ đã viết chỉ để câu trôi chảy hơn. Tất cả bảng trong Chương 6 đều lấy trước bước hỗ trợ này. Muốn đánh giá thêm lợi ích của ngữ cảnh trên demo cần một phép đo trước và sau trên cùng tập ảnh [8], [14].'
)

chapter(6,'Kết quả nghiên cứu UIT-HWDB và đánh giá các mô hình của nhóm')
sec(1,'Kết quả được công bố trong bài báo UIT-HWDB')
body(
 'Bài UIT-HWDB đánh giá năm mô hình trên ảnh từ và dòng: CRNN, BiCRNN, NRTR, TransformerOCR và AED. Bảng 6.1 chép các số liệu của Bảng IV trong bài báo, đơn vị phần trăm. Đây là các mô hình và cấu hình của tác giả, khác với năm mô hình nhóm cài đặt trong đề tài [1].'
)
tbl(['Mô hình tác giả','CER từ','WER từ','CER dòng','WER dòng'],[[r[0]]+[fmt(v) for v in r[1:]] for r in PAPER['rows']],'Kết quả gốc của các mô hình trên UIT-HWDB (%)','Bảng IV, [1]',[5.0,2.6,2.6,2.65,2.65])
body(
 'TransformerOCR có CER và WER thấp nhất trong bảng ở cả ảnh từ lẫn dòng: CER từ 5,29%, WER từ 10,37%, CER dòng 11,42% và WER dòng 21,67%. CRNN và NRTR có kết quả ảnh dòng kém hơn rõ so với ảnh từ trong thiết lập của tác giả. Bài báo liên hệ khác biệt này với cấu trúc trích xuất đặc trưng và sự phù hợp của mô hình với ảnh dòng dài.',
 'Phân tích lỗi của tác giả tập trung vào chữ số ít xuất hiện và chữ viết nguệch ngoạc. Tác giả gợi ý khai thác ý nghĩa câu để xử lý trường hợp khó, nhưng gợi ý đó không có nghĩa bài báo đã chứng minh một API LLM hiện nay làm giảm lỗi. Thiết kế ConvText của nhóm là một hướng thử nghiệm riêng, phải tự đo kết quả và không được gán sẵn lợi ích chỉ vì có dùng ngữ cảnh.',
 'Bài báo còn khảo sát thay đổi độ dày nét. Kết quả khác nhau tùy mô hình và phiên bản ảnh; tác giả kết luận có thể giữ phương pháp tạo dữ liệu đơn giản trong phạm vi nghiên cứu của họ. Nhóm không mở rộng kết luận này thành khẳng định rằng độ dày nét luôn không quan trọng với mọi bộ dữ liệu hoặc mọi cách chụp ảnh.'
)
sec(2,'Thước đo CER, WER và tỷ lệ khớp hoàn toàn')
body(
 'CER đo số lỗi thay thế, xóa và chèn ở cấp ký tự, chia cho số ký tự trong văn bản chuẩn. WER dùng cách tính tương tự ở cấp từ. Cả hai càng thấp càng tốt. Với nhãn “bé” và dự đoán “bế” sau chuẩn hóa NFC, có một ký tự sai trong hai ký tự nên CER là 50%; từ bị đọc sai nên WER là 100%. Đây là ví dụ giải thích phép đo, không phải số liệu toàn tập.',
 'Nếu nhãn là “bàn học” và dự đoán “bànhọc”, chỉ thiếu một dấu cách trong bảy ký tự nên CER khoảng 14,29%. Ở cấp từ, cần một thay thế và một xóa để biến hai từ chuẩn thành một từ dự đoán, nên WER bằng 100%. Ví dụ cho thấy lỗi khoảng trắng có thể ảnh hưởng mạnh đến WER.'
)
formula('CER = (S + D + I) / Nký_tự;    WER = (S + D + I) / Ntừ')
formula('CERtrung_bình = (CERtừ + CERdòng + CERđoạn) / 3')
body(
 'CER trung bình trong báo cáo cho mỗi loại ảnh một trọng số bằng nhau. Nó không phải CER gộp trên tất cả ảnh. Cách tính này tránh để số lượng ảnh từ áp đảo hoàn toàn ảnh dòng và đoạn, nhưng có thể chọn một trọng số tốt ở ảnh từ mà chưa tốt nhất ở ảnh dòng. Các bảng ghi theo %, tức giá trị tỷ lệ được nhân 100.',
 'Tỷ lệ khớp hoàn toàn đếm ảnh có toàn bộ câu dự đoán giống văn bản chuẩn. Ảnh đoạn thường dài nên chỉ một dấu hoặc khoảng trắng sai đã làm mẫu không còn khớp hoàn toàn. Vì vậy, tỷ lệ này thấp không có nghĩa mọi ký tự đều sai. Bài báo gốc mô tả thước đo dựa trên Damerau–Levenshtein, còn chương trình nhóm dùng Levenshtein; cùng cách gọi CER/WER chưa đủ để xem hai bảng là phép đo hoàn toàn tương đương.'
)
sec(3,'Năm thực nghiệm đã hoàn tất và trọng số được chọn')
body(
 'Năm mô hình trong báo cáo đã chạy đủ năm lượt ảnh từ và 60 lượt ảnh dòng/đoạn. Nhóm kiểm tra số lượt, trọng số được chọn và sự khớp nhau giữa tệp kết quả với trọng số trước khi tổng hợp. Bảng 6.2 cho thấy lượt được chọn và CER trung bình kiểm định. Không dùng điểm kiểm tra để đổi trọng số sau đó [14].'
)
tbl(['Mô hình','Lượt từ / dòng–đoạn','Lượt được chọn','CER kiểm định (%)'],[[NAMES[m],'5 / 60',E['models'][m]['result']['selected_epoch'],fmt(E['models'][m]['result']['validation_macro_cer']*100)] for m in NAMES],'Quá trình học hoàn tất và lựa chọn trọng số','[14]',[4.3,4.3,3.1,3.8])
body(
 'ContextHTR chọn lượt 9, CRNN–BiLSTM chọn lượt 28, còn CRNN–BiGRU và CNN–TCN chọn lượt 55. Trọng số ở lượt cuối vẫn được lưu để đối chiếu nhưng không thay thế lựa chọn bằng tập kiểm định. Điều này tránh cách hiểu rằng một mô hình chạy đủ 60 lượt thì bắt buộc dùng lượt 60 để tính mọi kết quả.'
)
fig('o-learning.png','CER trung bình kiểm định theo lượt học của năm mô hình','nhóm tổng hợp nhật ký huấn luyện [14]')
body(
 'Đường học giảm nhanh ở giai đoạn đầu rồi có dao động, cho thấy giảm lỗi trên dữ liệu học không bảo đảm giảm đều lỗi kiểm định. Giai đoạn sau chỉ cập nhật từ ảnh dòng và đoạn có thể làm năng lực ảnh từ suy giảm. Đây là một khả năng cần kiểm tra bằng thí nghiệm giữ thêm ảnh từ trong lịch học, không phải kết luận nhân quả chỉ từ hình đường học.'
)
sec(4,'Kết quả trên cùng tập kiểm tra')
body(
 'Tập kiểm tra gồm 18.020 ảnh từ, 1.224 ảnh dòng và 191 ảnh đoạn. Mọi mô hình dùng cùng cách chuẩn hóa nhãn và greedy CTC. Các bảng sau lấy trực tiếp kết quả OCR, không dùng từ điển bổ sung hoặc LLM sửa câu. Chênh lệch được trình bày ở độ chính xác hai chữ số thập phân; tệp kết quả giữ các giá trị đầy đủ.'
)
tbl(['Mô hình','CER từ','CER dòng','CER đoạn','CER trung bình'],[[NAMES[m]]+[fmt(E['models'][m]['result']['test_by_kind'][k]['cer']*100) for k in ['word','line','paragraph']]+[fmt(E['models'][m]['result']['test_macro_cer']*100)] for m in NAMES],'CER của năm mô hình trên tập kiểm tra (%)','[14]',[4.5,2.5,2.5,2.5,3.5])
fig('o-macro.png','CER trung bình trên tập kiểm tra của năm mô hình','nhóm tổng hợp từ [14]')
body(
 'CRNN–BiLSTM có CER trung bình thấp nhất, 12,82%, tiếp đến CRNN–BiGRU là 12,89%. Chênh lệch khoảng 0,07 điểm phần trăm khá nhỏ, trong khi mỗi mô hình mới có một lần chạy seed. Vì vậy, nhóm báo đây là thứ tự trong lần thử nghiệm hiện tại, chưa coi là bằng chứng BiLSTM luôn tốt hơn BiGRU.',
 'CNN–TCN có CER dòng thấp nhất, 6,94%, nhưng CER từ là 23,37% nên CER trung bình thành 14,82%. ContextHTR đạt CER đoạn thấp nhất trong năm mô hình, khoảng 14,02%, nhưng CER từ cao hơn hai mạng hồi quy cơ sở. Kết quả cho thấy không có một kiến trúc thắng ở mọi loại ảnh; tiêu chí chọn phải gắn với cách ứng dụng sẽ sử dụng.'
)
tbl(['Mô hình','WER từ','WER dòng','WER đoạn'],[[NAMES[m]]+[fmt(E['models'][m]['result']['test_by_kind'][k]['wer']*100) for k in ['word','line','paragraph']] for m in NAMES],'WER trên tập kiểm tra (%)','[14]',[5.3,3.4,3.4,3.4])
tbl(['Mô hình','Khớp ảnh từ','Khớp ảnh dòng','Khớp ảnh đoạn'],[[NAMES[m]]+[fmt(E['models'][m]['result']['test_by_kind'][k]['exact_match']*100) for k in ['word','line','paragraph']] for m in NAMES],'Tỷ lệ ảnh được nhận dạng đúng hoàn toàn (%)','[14]',[5.3,3.4,3.4,3.4])
body(
 'Ở ảnh từ, hai mô hình hồi quy nhận đúng hoàn toàn khoảng 62% số mẫu. Ở ảnh dòng, tỷ lệ của BiLSTM khoảng 14,71%. Với ảnh đoạn, BiLSTM, BiGRU, TCN và ConvText chưa có mẫu khớp toàn bộ trong tập kiểm tra này; ContextHTR có khoảng 0,52%, tương ứng một mẫu trong 191 mẫu. Câu dài làm chỉ số khớp toàn bộ khắt khe hơn nhiều so với CER.'
)
fig('o-levels.png','So sánh CER riêng cho ảnh từ, dòng và đoạn','nhóm tổng hợp từ [14]')
sec(5,'Đối chiếu TCN với ConvText và lợi ích của ngữ cảnh')
body(
 'ConvText đạt CER trung bình 14,84%, gần TCN là 14,82%. CER dòng của hai mô hình lần lượt là 6,99% và 6,94%; CER đoạn của ConvText khoảng 14,04%, thấp hơn TCN khoảng 14,14%. Trong cấu hình đã chạy, bổ sung mục tiêu ngữ cảnh chưa làm CER trung bình tốt hơn.',
 'So sánh này chưa phải phép loại bỏ thành phần có kiểm soát hoàn toàn: ConvText thêm bộ dự đoán, phép chiếu và cổng nên có nhiều tham số hơn TCN. Muốn biết tác dụng riêng của mục tiêu LLM, cần giữ cùng kiến trúc rồi bật/tắt mất mát phụ, thử nhiều seed và xem khoảng dao động. Báo cáo không gán cải thiện hay suy giảm cho một nguyên nhân khi chưa có thí nghiệm đó.',
 'Một khả năng là mô tả ngữ cảnh ở mức tài liệu quá rộng so với ảnh từ hoặc một dòng ngắn. Tín hiệu mục tiêu có thể không khớp nội dung nhỏ đang nhìn. Hướng tiếp theo là thử mục tiêu cùng phạm vi ảnh và thay đổi trọng số trên tập kiểm định. Những thay đổi này phải thuộc một đợt thử mới, không chỉnh sau khi đã xem điểm kiểm tra của đợt hiện tại.'
)
sec(6,'Phân tích ví dụ đúng và lỗi dấu')
fig('input.png','Một dòng được CRNN–BiLSTM đọc đúng hoàn toàn','mẫu kiểm tra và dự đoán trong [14]',maxheight=3)
body(
 'Văn bản chuẩn: “thành phòng tuyến bảo vệ, kiểm soát và làm chủ vùng biển.”. Dự đoán: “thành phòng tuyến bảo vệ, kiểm soát và làm chủ vùng biển.”. Ví dụ này cho thấy mô hình có thể giữ được dấu thanh, dấu phụ và dấu câu trong một dòng khá dài. Nó được chọn để giải thích đầu ra, không phải mẫu ngẫu nhiên đại diện cho toàn bộ 1.224 ảnh dòng.',
 'Ở ảnh “cậu bé năm xưa…”, lỗi “bé” thành “bế” chỉ khác một ký tự sau chuẩn hóa nhưng làm sai một từ. Các vị trí khác của câu vẫn đúng, nên cần dùng cả CER, WER và quan sát ảnh để giải thích. Một bước ngôn ngữ có thể thấy câu hợp lý nhưng điều đó chưa xác nhận nó đọc đúng dấu trong ảnh.'
)
fig('error.png','Ví dụ dấu trong từ “bé” bị mô hình đọc thành “bế”','mẫu kiểm tra và dự đoán trong [14]',maxheight=3)
body(
 'Các lỗi cần khảo sát tiếp gồm nhầm dấu, chữ có nét gần nhau, chèn/xóa khoảng trắng, tên riêng, chữ số và lỗi tách dòng ở ảnh đoạn. Nhóm chưa gán đầy đủ từng lỗi trên toàn tập vào các loại này, nên không đưa tỷ lệ phần trăm theo nhóm lỗi. Một vài ví dụ chỉ giúp giải thích hiện tượng, không thay cho thống kê phân loại sai số.'
)
sec(7,'So sánh với bài báo và giới hạn của kết quả')
body(
 'CER dòng 7,29% của BiLSTM nhóm nhỏ hơn con số 11,42% của TransformerOCR trong bảng gốc, nhưng hai con số không được đo cùng điều kiện. Cách chia dữ liệu, kiến trúc, tiền xử lý, phép đo khoảng cách và cách chọn trọng số khác nhau. Do đó, báo cáo không kết luận nhóm vượt nghiên cứu UIT-HWDB. Để so trực tiếp cần tái hiện cùng bộ chia và quy tắc đánh giá hoặc chạy lại các phương pháp trên cùng một giao thức.',
 'Một lần chạy cho mỗi mô hình chưa cho biết độ ổn định qua nhiều seed. Bộ dữ liệu tổng hợp từ nét viết và các ảnh cắt sẵn cũng chưa bao phủ ảnh điện thoại có giấy kẻ, bóng, nghiêng phối cảnh và bố cục nhiều cột. Việc chưa đối chiếu thủ công toàn bộ nhãn là giới hạn nữa khi phân tích những mẫu mà dự đoán và nhãn không trùng.',
 'Báo cáo chưa có phép đo đồng điều kiện về tốc độ, bộ nhớ và độ trễ của năm mô hình. Số tham số trong Chương 5 không thay thế phép đo đó. Đường xử lý ảnh đoạn còn phụ thuộc tách dải và mất mát CTC trên CPU, nên cần đo từng công đoạn nếu mục tiêu là tăng tốc ứng dụng.',
 'Để tiến gần sử dụng thực tế, nhóm cần một tập ảnh chụp mới có nhãn được kiểm tra, khóa cách đánh giá trước khi chọn mô hình, sau đó đo riêng lỗi dấu, chữ số và tên người. Với ngữ cảnh LLM tùy chọn trong demo, phải có đánh giá trước/sau trên cùng tập ảnh; nếu các ứng viên OCR đều thiếu đáp án thì việc chọn theo ngữ nghĩa cũng không tạo thêm bằng chứng nét chữ.'
)

heading('KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN',1)
body(
 'Phần đồ thị Hamilton đã mô hình hóa bàn cờ thành đồ thị nước mã, giải thích quy tắc Warnsdorff và cách Pohl xử lý trường hợp hòa, đồng thời cài ba cách tìm kiếm để đối chiếu. Trên bộ thử 125 ô xuất phát, cách kết hợp ưu tiên theo bậc với quay lui cho kết quả tốt hơn bản tham lam ở những trường hợp bị kẹt; riêng bàn 8×8 tìm được hành trình mở từ cả 64 ô trong giới hạn đã đặt.',
 'Phần OCR đã sử dụng đủ 119.162 ảnh ở ba mức từ, dòng và đoạn; xây dựng luồng tiền xử lý, CNN, mô hình chuỗi và CTC; đối chiếu năm mô hình đã hoàn tất lịch học. CRNN–BiLSTM có CER trung bình thấp nhất trong lần chạy này, 12,82%, trong khi CNN–TCN có CER dòng thấp nhất, 6,94%. Mục tiêu ngữ cảnh của ConvText chưa tạo cải thiện tổng thể so với TCN ở cấu hình đã thử.',
 'Hai phần cùng cho thấy cần hiểu cách tạo ra kết quả trước khi diễn giải một con số. Với mã đi tuần, phải kiểm tra hành trình và trạng thái dừng. Với OCR, phải biết tập dữ liệu, cách chọn trọng số và quy tắc chấm. Một hành trình thành công không chứng minh heuristic luôn đúng, cũng như một ví dụ OCR đọc đúng không chứng minh ứng dụng nhận tốt mọi kiểu chữ.',
 'Hướng tiếp theo của phần Hamilton là cài riêng phép phá hòa của Pohl, thử nhiều thứ tự nước đi và các loại bàn cờ khác dưới cùng giới hạn. Với OCR, nhóm cần thử việc giữ ảnh từ trong giai đoạn học chuỗi dài, so sánh có kiểm soát mục tiêu ngữ cảnh, chạy nhiều seed và đánh giá ảnh chụp mới. Những thay đổi đó phải được đo bằng thực nghiệm mới, giữ khả năng đối chiếu với kết quả đã báo cáo.'
)

heading('PHỤ LỤC: THÔNG TIN ĐỐI CHIẾU THỰC NGHIỆM',1)
heading('A. Chạy lại bài toán mã đi tuần',2)
body(
 'Chương trình thử nghiệm được lưu ở output/hamilton-slides-20261209/knight_tour.py. Bộ đầu vào gồm ba bàn vuông 5, 6 và 8, mọi ô xuất phát, ba cách giải và ba lần lặp. Thứ tự độ lệch nước đi được giữ cố định trong mã. Khi chạy lại, cần ghi phiên bản Python, máy tính, giới hạn nút và việc thời gian có bao gồm dựng/vẽ bàn cờ hay không.',
 'Tệp kết quả lưu từng trường hợp, trạng thái, hành trình, số nút, số lần quay lui và thời gian trung vị. Ví dụ hành trình kín 8×8 và trường hợp 3×3 được lưu riêng với phép đo chính. Nhờ vậy, có thể kiểm tra đường đi từng ô mà không dựa vào hình đã vẽ trong báo cáo.'
)
heading('B. Trọng số OCR và nguồn số liệu',2)
body(
 'Nguồn số liệu năm mô hình là bộ kết quả đã lưu của đợt huấn luyện đầy đủ, được đối chiếu với các mô hình trong models/full-corpus-20261208. Mỗi mô hình đi cùng thông tin cấu trúc, bảng ký tự, nhật ký học, trọng số tốt nhất và dự đoán trên tập kiểm tra. Khi tái lập, phải giữ các thành phần này cùng phiên bản; đổi bảng ký tự mà giữ nguyên trọng số có thể làm sai cách đọc đầu ra.',
 'Dấu kiểm tra SHA-256 trong bảng dưới chỉ rút gọn để nhận diện. Muốn xác minh tệp cần dùng đủ chuỗi trong hồ sơ thực nghiệm. Các tệp cấu hình khóa API không thuộc dữ liệu đánh giá và không được đưa vào báo cáo.'
)
chapter_no="A"
tbl(['Mô hình','Lượt chọn','SHA-256 trọng số, rút gọn'],[[NAMES[m],E['models'][m]['result']['selected_epoch'],E['models'][m]['result']['checkpoint_sha256'][:16]+'…'] for m in NAMES],'Định danh trọng số dùng cho bảng kết quả OCR','[14]',[4.9,2.8,7.8])
heading('C. Phạm vi của các hình và bảng',2)
body(
 'Hình bàn cờ và các biểu đồ thực nghiệm do nhóm tạo từ dữ liệu đã lưu. Sơ đồ tạo UIT-HWDB được nhóm vẽ lại theo bài báo, không phải ảnh chụp giao diện tạo dữ liệu do nhóm tự phát triển. Ảnh chữ viết tay thuộc bộ UIT-HWDB. Hình màu đặc trưng được tạo từ các giá trị CNN thật và chỉ dùng để mô tả kích thước, không được xem là lời giải thích chính xác vị trí mô hình đang chú ý.',
 'Các bảng có tiêu đề kết quả của bài báo giữ số liệu tác giả. Các bảng kết quả của nhóm dùng cùng năm mô hình, cùng cách chia dữ liệu và cùng greedy CTC. Những cấu hình chưa được thử, so sánh chưa chạy hoặc số đo tốc độ chưa thực hiện không được trình bày như kết quả đã có.'
)

heading('TÀI LIỆU THAM KHẢO',1)
refs=[
 ('[1] N. H. Nguyen, D. T. D. Vo và K. V. Nguyen (2022). UIT-HWDB: Using Transferring Method to Construct A Novel Benchmark for Evaluating Unconstrained Handwriting Image Recognition in Vietnamese. RIVF; arXiv:2211.05407. Các mục IV, V và Bảng IV.','https://arxiv.org/abs/2211.05407'),
 ('[2] A. Graves, S. Fernández, F. Gomez và J. Schmidhuber (2006). Connectionist Temporal Classification: Labelling Unsegmented Sequence Data with Recurrent Neural Networks. ICML, tr. 369–376.','https://www.cs.toronto.edu/~graves/icml_2006.pdf'),
 ('[3] B. Shi, X. Bai và C. Yao. An End-to-End Trainable Neural Network for Image-based Sequence Recognition and Its Application to Scene Text Recognition. IEEE TPAMI 39(11), tr. 2298–2304; bản thảo arXiv:1507.05717.','https://arxiv.org/abs/1507.05717'),
 ('[4] S. Bai, J. Z. Kolter và V. Koltun (2018). An Empirical Evaluation of Generic Convolutional and Recurrent Networks for Sequence Modeling. arXiv:1803.01271.','https://arxiv.org/abs/1803.01271'),
 ('[5] A. Vaswani và cộng sự (2017). Attention Is All You Need. NeurIPS.','https://arxiv.org/abs/1706.03762'),
 ('[6] N. Reimers và I. Gurevych (2019). Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. EMNLP-IJCNLP. Tài liệu tham khảo cho biểu diễn ngữ nghĩa.','https://arxiv.org/abs/1908.10084'),
 ('[7] PaddlePaddle. Tài liệu thư viện học sâu, API mạng chuỗi và CTC.','https://www.paddlepaddle.org.cn/documentation/docs/en/api/index_en.html'),
 ('[8] Nhóm thực hiện. Mã nguồn ORCVietNamese, nhánh BaoLong.','https://github.com/baolong06/ORCVietNamese/tree/BaoLong'),
 ('[9] KhoaLeDang2375. Recognizing-Vietnamese-handwriting. Nguồn tham khảo các notebook và giao diện ban đầu.','https://github.com/KhoaLeDang2375/Recognizing-Vietnamese-handwriting'),
 ('[10] I. Pohl (1967). A method for finding Hamilton paths and Knight’s tours. Communications of the ACM, 10(7), tr. 446–449.','https://doi.org/10.1145/363427.363463'),
 ('[11] W. T. Trotter. Math 3012, Lecture 8. Georgia Institute of Technology. Phần đường đi và chu trình Hamilton.','https://trotter.math.gatech.edu/math-3012/3012-Lecture-8.pdf'),
 ('[12] Nhóm tác giả UIT-HWDB. Kho dữ liệu phát hành; số lượng ảnh đoạn trong báo cáo còn được kiểm tra trực tiếp trên bản dữ liệu của nhóm.','https://github.com/hieunghia-pat/UIT-HWDB-dataset'),
 ('[13] Nhóm thực hiện (09/12/2026). Chương trình knight_tour.py và experiment/results.json: 125 ô xuất phát, ba cách giải, ba lần lặp. Hồ sơ thực nghiệm lưu cùng mã nguồn báo cáo.',''),
 ('[14] Nhóm thực hiện (08/12/2026). Hồ sơ năm mô hình OCR đã hoàn tất: cấu hình, lịch học, trọng số chọn theo tập kiểm định và dự đoán trên tập kiểm tra. Số liệu trong evidence_snapshot.json, đối chiếu với bộ mô hình full-corpus-20261208.','')
]
for t,url in refs:
 p=add(t,size=12);p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.line_spacing=1.1;p.paragraph_format.space_after=Pt(4);p.paragraph_format.keep_with_next=bool(url)
 if url:
  p=add(url,size=11);p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.line_spacing=1.1;p.paragraph_format.space_after=Pt(8)
body('Báo cáo hoàn thiện tháng 12 năm 2026. Số liệu OCR được tổng hợp từ năm thực nghiệm hoàn tất ngày 08/12/2026; số liệu mã đi tuần lấy từ lần chạy ngày 09/12/2026.')
