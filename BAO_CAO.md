# Bài tập RabbitMQ: thông báo đăng ký môn

Python + pika, RabbitMQ 3 (Docker).

```
                                        ┌─► queue email          ─► email_sv.py
dang_ky.py ─► exchange dang_ky_mon ─────┼─► queue hoc_phi        ─► hoc_phi.py
               (fanout, durable)        ├─► queue thoi_khoa_bieu ─► thoi_khoa_bieu.py
                                        └─► queue thong_ke       ─► thong_ke.py
```

Thông báo: `{"ma_thong_bao", "ma_sv", "ma_mon", "so_tin_chi"}`, gửi dạng persistent. Consumer dùng queue durable và ack thủ công.

```bash
docker run -d --name rabbitmq-dkm -p 5672:5672 rabbitmq:3-management
pip install pika
python email_sv.py         # terminal 1
python hoc_phi.py          # terminal 2
python thoi_khoa_bieu.py   # terminal 3
python dang_ky.py gui SV001 INT3105 3      # gửi
python dang_ky.py gui-lai <ma_thong_bao>   # gửi lại thông báo cũ
```

## Câu 1. Đăng ký 1 môn: Email, Học phí, TKB có đều nhận không?

**Có.** Exchange fanout chép thông báo vào mọi queue đã bind. Mỗi chương trình có queue riêng nên cả 3 đều nhận được.

**Đăng ký**

![Đăng ký](screenshots/cau1_dang_ky.png)

**Email**

![Email](screenshots/cau1_email.png)

**Học phí**

![Học phí](screenshots/cau1_hoc_phi.png)

**Thời khóa biểu**

![Thời khóa biểu](screenshots/cau1_tkb.png)

## Câu 2. Cả 3 chương trình cùng đọc một hàng đợi thì sao?

**Mỗi thông báo chỉ đến 1 chương trình** (chia round-robin). Gửi 6 thông báo thì mỗi bên nhận 2, sai nghiệp vụ. Lý do: trong một queue, mỗi message chỉ giao cho một consumer (competing consumers).

**Đăng ký: gửi 6 thông báo**

![Đăng ký: gửi 6 thông báo](screenshots/cau2_dang_ky.png)

**Email (--queue chung)**

![Email (--queue chung)](screenshots/cau2_email.png)

**Học phí (--queue chung)**

![Học phí (--queue chung)](screenshots/cau2_hoc_phi.png)

**Thời khóa biểu (--queue chung)**

![Thời khóa biểu (--queue chung)](screenshots/cau2_tkb.png)

## Câu 3. Tắt Học phí, đăng ký 5 môn rồi bật lại: có nhận đủ 5 không?

**Nếu dùng queue tạm (exclusive) thì mất cả 5**, vì queue bị xóa khi Học phí tắt.

**Học phí (queue tạm): tắt, rồi bật lại sau khi gửi 5 môn → không nhận gì**

![Học phí (queue tạm): tắt, rồi bật lại sau khi gửi 5 môn → không nhận gì](screenshots/cau3a_hoc_phi.png)

**Đăng ký: gửi 5 môn trong lúc Học phí tắt**

![Đăng ký: gửi 5 môn trong lúc Học phí tắt](screenshots/cau3a_dang_ky.png)

**Sửa:** dùng **queue durable**, **message persistent** và **ack thủ công**. Thông báo nằm chờ trong queue, kể cả khi restart broker. Bật lại Học phí thì nhận đủ 5/5.

**Đăng ký: gửi 5 môn trong lúc Học phí tắt**

![Đăng ký: gửi 5 môn trong lúc Học phí tắt](screenshots/cau3b_dang_ky.png)

**RabbitMQ: queue giữ 5 thông báo, kể cả sau khi restart broker**

![RabbitMQ: queue giữ 5 thông báo, kể cả sau khi restart broker](screenshots/cau3b_rabbitmq.png)

**Học phí (queue durable): bật lại → nhận đủ 5**

![Học phí (queue durable): bật lại → nhận đủ 5](screenshots/cau3b_hoc_phi.png)

## Câu 4. Thêm chương trình Thống kê sĩ số có phải sửa Đăng ký không?

**Không.** Chỉ cần tạo queue `thong_ke` rồi bind vào exchange có sẵn. Đăng ký không biết ai đang nghe (loose coupling).

**Thống kê sĩ số (chương trình mới)**

![Thống kê sĩ số (chương trình mới)](screenshots/cau4_thong_ke.png)

**Đăng ký (không sửa)**

![Đăng ký (không sửa)](screenshots/cau4_dang_ky.png)

**RabbitMQ: queue thong_ke được bind vào exchange**

![RabbitMQ: queue thong_ke được bind vào exchange](screenshots/cau4_rabbitmq.png)

## Câu 5. Một thông báo bị gửi 2 lần: học phí có bị cộng 2 lần không?

**Có**, nếu không chống trùng: 3.000.000đ thay vì 1.500.000đ.

**Đăng ký: gửi rồi gửi lại cùng mã**

![Đăng ký: gửi rồi gửi lại cùng mã](screenshots/cau5a_dang_ky.png)

**Học phí --no-dedup: bị cộng 2 lần**

![Học phí --no-dedup: bị cộng 2 lần](screenshots/cau5a_hoc_phi.png)

**Sửa (idempotent consumer):** Học phí lưu các `ma_thong_bao` đã xử lý và bỏ qua mã đã gặp. Gửi lại vẫn giữ mã cũ.

**Đăng ký: gửi rồi gửi lại 2 lần cùng mã**

![Đăng ký: gửi rồi gửi lại 2 lần cùng mã](screenshots/cau5b_dang_ky.png)

**Học phí (chống trùng): bỏ qua bản trùng**

![Học phí (chống trùng): bỏ qua bản trùng](screenshots/cau5b_hoc_phi.png)
