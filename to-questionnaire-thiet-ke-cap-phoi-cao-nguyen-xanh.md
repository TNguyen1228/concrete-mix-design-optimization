# Bảng câu hỏi: Quy trình thiết kế cấp phối và dữ liệu thí nghiệm bê tông

**Mục đích:** Tìm hiểu cách Quý công ty thiết kế cấp phối bê tông và những dữ liệu thí nghiệm hiện đang lưu giữ. Từ đó, chúng tôi đánh giá xem có thể xây dựng một mô hình dự báo cường độ bê tông dựa trên chính vật liệu và kinh nghiệm sản xuất của Quý công ty hay không.

**Người gửi:** [Tên của bạn]
**Người nhận:** Ban lãnh đạo Công ty Cao Nguyên Xanh
**Câu trả lời sẽ được dùng để:** Đánh giá tính khả thi của dự án, và nếu khả thi thì đề xuất cách phối hợp cùng phạm vi dữ liệu cần dùng. Câu trả lời chỉ được dùng cho mục đích này và không chia sẻ cho bên thứ ba.

## Bối cảnh

Chúng tôi đang nghiên cứu một mô hình máy tính dự báo cường độ chịu nén của bê tông từ thành phần cấp phối. Mô hình giúp đánh giá trước một cấp phối mới, từ đó giảm số mẻ trộn thử và thời gian chờ kết quả 28 ngày.

Cách tiếp cận chúng tôi áp dụng dựa trên một công trình đã công bố (Ziolkowski và cộng sự, 2021). Điểm mấu chốt của cách này là mô hình sử dụng kết quả của các mẻ thử *cùng nguồn vật liệu* để hiệu chỉnh dự báo.

Khi thử nghiệm trên một bộ dữ liệu công khai của nước ngoài, mô hình sai số trung bình khoảng 7 MPa. Mức này chưa đủ để dùng trong thực tế. Nguyên nhân chính là dữ liệu đó không đến từ vật liệu và quy trình của một đơn vị sản xuất cụ thể.

Vì vậy, chúng tôi cần hiểu quy trình thực tế và dữ liệu thực tế của một nhà sản xuất như Quý công ty.

## Dữ liệu cấp phối và kết quả thí nghiệm

### Phòng thí nghiệm có lưu lại cấp phối và kết quả nén mẫu của các mẻ đã sản xuất hoặc trộn thử không?

_Lý do hỏi: đây là điều kiện tiên quyết. Nếu không có dữ liệu thì không thể xây dựng mô hình riêng cho Quý công ty._

>

### Ước tính có khoảng bao nhiêu cấp phối (hoặc mẻ) đã có kết quả nén được lưu lại?

_Gợi ý: dưới 100 / 100–500 / 500–2.000 / trên 2.000 / không rõ._

>

### Dữ liệu này được lưu giữ từ khoảng năm nào đến nay?

>

### Dữ liệu hiện được lưu ở dạng nào?

_Gợi ý: sổ sách giấy, file Excel, phần mềm điều khiển trạm trộn, phần mềm quản lý phòng thí nghiệm, hoặc hình thức khác._

>

### Mỗi bản ghi thường có những thông tin nào?

_Lý do hỏi: độ chính xác của mô hình phụ thuộc nhiều vào việc có ghi lại nguồn và loại vật liệu hay không, không chỉ khối lượng. Xin đánh dấu các mục có ghi._

- [ ] Khối lượng từng thành phần (xi măng, nước, cát, đá, phụ gia khoáng như tro bay, xỉ…)
- [ ] Loại và nguồn xi măng (nhà máy, chủng loại, lô)
- [ ] Loại và nguồn cốt liệu (mỏ, cỡ hạt)
- [ ] Tên và liều lượng phụ gia hóa học
- [ ] Độ sụt
- [ ] Tuổi mẫu khi nén (3, 7, 28 ngày…)
- [ ] Kết quả nén của từng mẫu (không chỉ giá trị trung bình)
- [ ] Ngày sản xuất hoặc ngày trộn thử
- [ ] Khác:

>

### Phòng thí nghiệm có thể chia sẻ một phần dữ liệu này cho mục đích nghiên cứu không?

>

## Quy trình thiết kế cấp phối

### Khi nhận yêu cầu một mác bê tông mới, Phòng thí nghiệm thiết kế cấp phối theo phương pháp hoặc tiêu chuẩn nào?

_Gợi ý: theo TCVN hoặc chỉ dẫn của Bộ Xây dựng, theo ACI, theo bảng tra và kinh nghiệm, dựa trên cấp phối cũ đã đạt, hoặc thuê đơn vị tư vấn._

>

### Thông thường cần trộn thử bao nhiêu mẻ trước khi chốt một cấp phối?

>

### Mất bao lâu từ khi nhận yêu cầu đến khi chốt được cấp phối?

_Lý do hỏi: giúp xác định mô hình có thể tiết kiệm thời gian ở bước nào._

>

### Khi mẻ thử không đạt cường độ yêu cầu, cấp phối thường được điều chỉnh như thế nào?

>

### Cường độ của mẻ thử được kiểm tra ở những tuổi nào?

>

### Phòng thí nghiệm có dùng kết quả nén sớm (3 hoặc 7 ngày) để dự đoán cường độ 28 ngày không?

_Lý do hỏi: nếu có, đây có thể là hướng ứng dụng thực tế và chính xác nhất của mô hình._

>

### Khó khăn hoặc tốn kém lớn nhất trong quy trình thiết kế cấp phối hiện nay là gì?

>

## Đầu mối liên hệ

### Ai là người nắm rõ nhất về quy trình và dữ liệu để đội ngũ phát triển trao đổi chi tiết hơn?

_Ghi rõ họ tên, chức vụ và cách liên hệ._

>

## Thông tin khác

Có điều gì chúng tôi chưa hỏi nhưng Quý công ty thấy nên biết, hoặc có câu hỏi nào dành cho chúng tôi không?

>
