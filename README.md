# Concrete mix design optimization

Tái hiện mô hình thích nghi MAFM21 (Ziolkowski et al., *Materials* 2021) trên bộ dữ liệu cường độ bê tông UCI, kèm mô hình dự báo độ sụt và tối ưu cấp phối đa mục tiêu bằng NSGA-II (chi phí, CO2, cường độ 28 ngày).

## Cài đặt và chạy

```bash
pip install -r requirements.txt
python -m pytest -q
python -m mafm.train --age 28 --seeds 5      # mô hình cường độ (MAFM21 + baseline)
python -m mafm.slump                         # mô hình độ sụt
python -m mafm.optimize --target 40          # tối ưu cấp phối mác 40 MPa
```

Kết quả nằm trong `results/`. Chi tiết kiến trúc và các bất biến được kiểm thử: xem `CLAUDE.md`.

## Nguồn dữ liệu

Dữ liệu không nằm trong repo. Tải từ UCI rồi giải nén vào thư mục gốc của repo:

- https://archive.ics.uci.edu/dataset/165/concrete+compressive+strength → `concrete+compressive+strength/Concrete_Data.xls`
- https://archive.ics.uci.edu/dataset/182/concrete+slump+test → `concrete+slump+test/slump_test.data`

- **Concrete Compressive Strength** — Copyright Prof. I-Cheng Yeh. Bài báo trích dẫn bắt buộc: I-Cheng Yeh, "Modeling of strength of high performance concrete using artificial neural networks," *Cement and Concrete Research* 28(12):1797–1808, 1998. Xem `concrete+compressive+strength/Concrete_Readme.txt`.
- **Concrete Slump Test** — Yeh, I. (2007). UCI Machine Learning Repository, https://doi.org/10.24432/C5FG7D (CC BY 4.0). Yeh, *Cement and Concrete Composites* 29(6):474–480, 2007.
- Mô hình tham chiếu: Ziolkowski et al., "Model-Based Adaptive Machine Learning Approach in Concrete Mix Design", *Materials* 2021.
