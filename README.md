# Tối ưu cấp phối bê tông bằng học máy

Dự án dự báo cường độ chịu nén và độ sụt của bê tông từ thành phần cấp phối, rồi dùng mô hình cường độ để tìm các cấp phối đạt cường độ yêu cầu với chi phí và lượng phát thải CO₂ thấp.

| Phần | Lệnh | Việc thực hiện |
|---|---|---|
| Dự báo cường độ | `python -m mafm.train` | Tái hiện mô hình thích nghi MAFM21 (Ziolkowski và cộng sự, 2021) trên bộ dữ liệu công khai của UCI |
| Dự báo độ sụt | `python -m mafm.slump` | So sánh sáu mô hình trên 103 cấp phối |
| Tối ưu cấp phối | `python -m mafm.optimize` | Tối ưu đa mục tiêu bằng thuật toán NSGA-II: chi phí, CO₂ và cường độ 28 ngày |

> **Lưu ý:** cường độ và độ sụt ở đây là giá trị do mô hình ước tính, không phải kết quả thí nghiệm. Mọi cấp phối đề xuất đều phải trộn thử và nén mẫu trước khi sử dụng.

## Kết quả chính

### Cường độ 28 ngày

Trung bình ± độ lệch chuẩn trên tập kiểm tra của 5 lần chia dữ liệu ngẫu nhiên, với 417 cấp phối. RMSE là căn bậc hai của sai số bình phương trung bình, càng thấp càng tốt.

| Mô hình | Sai số tuyệt đối trung bình (MPa) | RMSE (MPa) | R² |
|---|---|---|---|
| Lấy trung bình 2 cấp phối gần nhất (`knn_ref`) | 5,51 ± 0,26 | 7,71 ± 0,33 | 0,710 ± 0,059 |
| Mạng nơ-ron cơ sở (`baseline`) | 5,21 ± 0,49 | 7,30 ± 0,54 | 0,741 ± 0,054 |
| **Mô hình thích nghi (`adaptive`)** | **5,01 ± 0,69** | **7,03 ± 1,16** | **0,762 ± 0,058** |

Mô hình thích nghi có RMSE thấp hơn mạng cơ sở ở 4 trên 5 lần chia, nhưng mức cải thiện trung bình (khoảng 0,3 MPa) nhỏ hơn độ dao động giữa các lần chia, nên chưa thể xem là chắc chắn. Kết quả khi dùng mọi tuổi bê tông nằm trong [`results/ageall/summary.md`](results/ageall/summary.md).

### Độ sụt

Mạng nơ-ron cho kết quả tốt nhất trong sáu mô hình: RMSE 6,15 ± 0,24 cm và R² 0,500 ± 0,039. Sai số này còn lớn, vì vậy độ sụt chưa được đưa vào bước tối ưu. Bảng đầy đủ: [`results/slump/summary.md`](results/slump/summary.md).

### Tối ưu với cường độ yêu cầu 40 MPa

Khối lượng tính bằng kg cho 1 m³ bê tông.

| Phương án | Xi măng | Xỉ lò cao | Tro bay | Nước | Phụ gia siêu dẻo | Đá | Cát | Chi phí (đồng/m³) | CO₂ (kg/m³) | Cường độ dự báo (MPa) |
|---|---|---|---|---|---|---|---|---|---|---|
| Rẻ nhất | 200 | 310 | 5 | 206 | 0,0 | 974 | 609 | 896.496 | 204 | 40,0 |
| Ít CO₂ nhất | 155 | 110 | 127 | 157 | 8,0 | 1020 | 747 | 1.053.663 | 162 | 40,3 |
| Cường độ cao nhất | 274 | 183 | 129 | 162 | 10,8 | 812 | 765 | 1.233.596 | 274 | 75,6 |
| Cân bằng | 274 | 182 | 132 | 165 | 4,8 | 833 | 747 | 1.082.256 | 272 | 69,7 |

![Các phương án Pareto với cường độ yêu cầu 40 MPa](results/nsga2/f28_40/pareto.png)

Để đối chiếu, trong dữ liệu gốc đã có cấp phối đo được 40,9 MPa với chi phí 833.410 đồng/m³, rẻ hơn phương án "rẻ nhất" ở trên, và cấp phối đo được 44,6 MPa với 151 kg CO₂/m³, ít hơn phương án "ít CO₂ nhất". Ở mức 40 MPa, bước tối ưu vì vậy chưa vượt được các cấp phối đã biết. Kết quả cho [30 MPa](results/nsga2/f28_30/summary.md), [40 MPa](results/nsga2/f28_40/summary.md) và [60 MPa](results/nsga2/f28_60/summary.md) đều có phần đối chiếu này.

## Cài đặt

Dự án được phát triển với Python 3.12. Chạy mọi lệnh từ thư mục gốc của kho mã:

```bash
git clone https://github.com/TNguyen1228/concrete-mix-design-optimization.git
cd concrete-mix-design-optimization
pip install -r requirements.txt
```

### Tải dữ liệu

Dữ liệu gốc không nằm trong kho mã. Tải hai bộ dữ liệu dưới đây, giải nén và đặt đúng đường dẫn:

| Bộ dữ liệu | Đường dẫn cần có |
|---|---|
| [Concrete Compressive Strength](https://archive.ics.uci.edu/dataset/165/concrete+compressive+strength) | `concrete+compressive+strength/Concrete_Data.xls` |
| [Concrete Slump Test](https://archive.ics.uci.edu/dataset/182/concrete+slump+test) | `concrete+slump+test/slump_test.data` |

### Kiểm tra cài đặt

```bash
python -m pytest -q
```

Phần lớn kiểm thử đọc dữ liệu gốc, nên sẽ báo `FileNotFoundError` nếu thiếu một trong hai tệp trên.

## Sử dụng

Mỗi lệnh ghi kết quả vào `results/` và **ghi đè kết quả cũ** cùng tên. Thêm `--out <thư mục>` để ghi ra nơi khác, hoặc `--quick` để chạy thử nhanh với mô hình nhỏ. Xem mọi tùy chọn bằng `--help`.

### Dự báo cường độ

```bash
python -m mafm.train --age 28 --seeds 5                        # chỉ dùng cường độ 28 ngày
python -m mafm.train --age all --seeds 5                       # dùng mọi tuổi, thêm log(tuổi) làm đầu vào
python -m mafm.train --quick --seeds 1 --out results/chay_thu  # chạy thử
```

Lần chạy đầy đủ mất vài phút cho mỗi lần chia dữ liệu. Cảnh báo `ConvergenceWarning` là bình thường, do số vòng lặp huấn luyện bị giới hạn.

### Dự báo độ sụt

```bash
python -m mafm.slump --repeats 5
```

### Tối ưu cấp phối

```bash
python -m mafm.optimize --target 40               # cường độ 28 ngày từ 40 MPa trở lên
python -m mafm.optimize --target 40 --margin 5    # cộng thêm 5 MPa dự phòng
python -m mafm.optimize --target 40 --no-fly-ash  # không dùng tro bay
```

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--target` | bắt buộc | Cường độ 28 ngày yêu cầu (MPa) |
| `--margin` | 0 | Phần dự phòng cộng vào cường độ yêu cầu (MPa) |
| `--model` | `both` | Mô hình cường độ: `both`, `extratrees` hoặc `dnn` |
| `--max-gap` | 10 | Chênh lệch tối đa giữa hai mô hình khi dùng `both` (MPa) |
| `--no-slag`, `--no-fly-ash` | tắt | Loại xỉ lò cao hoặc tro bay khỏi cấp phối |
| `--materials` | `materials.csv` | Tệp đơn giá, hệ số CO₂ và khối lượng riêng |

Đơn giá thay đổi theo thời gian và địa phương, vì vậy hãy sửa [`materials.csv`](materials.csv) theo vật liệu thực tế trước khi chạy. Đơn giá và hệ số CO₂ hiện tại lấy từ một đồ án tốt nghiệp; khối lượng riêng là giá trị điển hình giả định.

### Dùng công thức đã xuất

Các mạng nơ-ron được xuất thành tệp Python độc lập, không cần cài thư viện nào:

```python
from results.age28.baseline_formula import predict

cement, slag, fly_ash, water = 200, 100, 50, 175
strength = predict(
    cement, slag, fly_ash, water,
    superplasticizer=5, coarse_agg=950, fine_agg=800,
    w_c=water / cement,
    w_b=water / (cement + slag + fly_ash),
)
print(f"{strength:.1f} MPa")
```

Công thức của mô hình thích nghi (`mafm_formula.py`) còn cần thành phần và cường độ đo được của hai cấp phối tham chiếu.

## Cách hoạt động

**Mô hình thích nghi.** Ngoài cấp phối cần dự báo, mạng nơ-ron còn nhận hai cấp phối tham chiếu kèm cường độ đã đo của chúng. Bài báo gốc lấy hai cấp phối cùng mẻ. Dữ liệu UCI không ghi mẻ trộn, nên dự án dùng hai cấp phối gần nhất về thành phần, chỉ chọn trong tập huấn luyện. Dữ liệu được chia 60/20/20 cho huấn luyện, lựa chọn và kiểm tra, và một cấp phối không bao giờ xuất hiện ở hai tập.

**Độ sụt.** Vì chỉ có 103 cấp phối, các mô hình được đánh giá bằng kiểm định chéo lồng nhau thay cho một lần chia duy nhất.

**Tối ưu.** Thuật toán tối ưu dễ tìm đến những điểm mà mô hình dự báo quá lạc quan. Để hạn chế điều đó, mỗi phương án phải:

- có thành phần và các tỷ lệ nằm trong phạm vi của dữ liệu;
- không quá xa các cấp phối đã biết;
- có lượng nước phù hợp với lượng phụ gia siêu dẻo;
- được cả hai mô hình (ExtraTrees và mạng nơ-ron) dự báo đạt yêu cầu, với chênh lệch không quá `--max-gap`.

Lượng cát được tính để lấp đầy 1 m³ sau khi trừ các vật liệu khác và không khí.

## Giới hạn

- Dữ liệu huấn luyện là dữ liệu công khai của nước ngoài. Muốn áp dụng cho một trạm trộn cụ thể, cần huấn luyện lại bằng số liệu thí nghiệm của chính vật liệu ở đó.
- RMSE khoảng 7 MPa chưa đủ nhỏ để thay thế trộn thử.
- Lượng CO₂ chỉ tính khâu sản xuất vật liệu, chưa tính vận chuyển và thi công.
- Bước tối ưu không kiểm soát độ sụt.

## Cấu trúc kho mã

```text
mafm/
  data.py, adaptive.py    đọc và chia dữ liệu, chọn cấp phối tham chiếu
  model.py, export.py     huấn luyện mạng nơ-ron, xuất thành công thức
  train.py                thí nghiệm dự báo cường độ
  slump.py                thí nghiệm dự báo độ sụt
  nsga2.py, optimize.py   thuật toán NSGA-II và bài toán tối ưu cấp phối
tests/                    kiểm thử
materials.csv             đơn giá, hệ số CO₂, khối lượng riêng
results/
  age28/, ageall/         kết quả dự báo cường độ
  slump/                  kết quả dự báo độ sụt
  nsga2/                  kết quả tối ưu cho 30, 40 và 60 MPa
  f28_inferred/           cường độ 28 ngày suy ra cho cấp phối chỉ đo ở tuổi khác
  bao_cao/                bài trình bày
```

Chi tiết kiến trúc và các điều kiện mà kiểm thử bảo vệ nằm trong [`CLAUDE.md`](CLAUDE.md). Kho mã còn có một [bảng câu hỏi](to-questionnaire-thiet-ke-cap-phoi-cao-nguyen-xanh.md) để khảo sát quy trình và dữ liệu thí nghiệm của nhà sản xuất bê tông.

## Nguồn và trích dẫn

- **Dữ liệu cường độ:** bản quyền thuộc Prof. I-Cheng Yeh. Khi sử dụng lại phải giữ thông báo bản quyền này và trích dẫn: I-Cheng Yeh, "Modeling of strength of high performance concrete using artificial neural networks," *Cement and Concrete Research* 28(12):1797–1808, 1998.
- **Dữ liệu độ sụt:** Yeh, I. (2007). Concrete Slump Test. UCI Machine Learning Repository. https://doi.org/10.24432/C5FG7D, giấy phép CC BY 4.0. Bài báo đi kèm: Yeh, *Cement and Concrete Composites* 29(6):474–480, 2007.
- **Mô hình tham chiếu:** Ziolkowski và cộng sự, "Model-Based Adaptive Machine Learning Approach in Concrete Mix Design," *Materials*, 2021.
