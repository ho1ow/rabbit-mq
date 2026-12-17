# Bài tập RabbitMQ: thông báo đăng ký môn

Ngôn ngữ: **Python + pika**. Broker: RabbitMQ 3 (Docker).

## 1. Kiến trúc

```
                                        ┌─► queue "email"          ──► email_sv.py
dang_ky.py ──► exchange "dang_ky_mon" ──┼─► queue "hoc_phi"        ──► hoc_phi.py
 (publisher)    (fanout, durable)       ├─► queue "thoi_khoa_bieu" ──► thoi_khoa_bieu.py
                                        └─► queue "thong_ke"       ──► thong_ke.py   (câu 4)
```

Thông báo (JSON, `delivery_mode=persistent`):

```json
{"ma_thong_bao": "18e26179", "ma_sv": "SV001", "ma_mon": "INT3105", "so_tin_chi": 3}
```

| File | Vai trò |
|---|---|
| `common.py` | Khai báo exchange fanout durable; hàm `run_consumer` dùng chung: queue durable, `prefetch=1`, **ack thủ công** sau khi xử lý xong |
| `dang_ky.py` | `gui <sv> <mon> <tc>` gửi thông báo mới (mã riêng = uuid); `gui-lai <ma>` gửi lại thông báo cũ (lưu ở `da_gui.jsonl`) |
| `email_sv.py` | In "Đã gửi email cho SV…" (không đặt tên `email.py` để tránh đè module chuẩn `email` của Python) |
| `hoc_phi.py` | Cộng `số tín chỉ × đơn giá` (`--don-gia`, mặc định 500.000đ), in tổng tiền; chống trùng theo `ma_thong_bao` |
| `thoi_khoa_bieu.py` | Thêm môn, in danh sách môn của SV |
| `thong_ke.py` | Thống kê sĩ số từng môn (câu 4) |
| `demo.py` | Tự chạy 5 kịch bản và xuất ảnh vào `screenshots/` |

Cờ để tái hiện lỗi: `--queue chung` (câu 2), `--tam` dùng queue tạm (câu 3), `--no-dedup` tắt chống trùng (câu 5).

### Chạy

```bash
docker run -d --name rabbitmq-dkm -p 5672:5672 -p 15672:15672 rabbitmq:3-management
python -m venv .venv && .venv/bin/pip install pika pillow

# mỗi lệnh ở một terminal
.venv/bin/python email_sv.py
.venv/bin/python hoc_phi.py --don-gia 500000
.venv/bin/python thoi_khoa_bieu.py
.venv/bin/python dang_ky.py gui SV001 INT3105 3

# hoặc chạy lại toàn bộ kịch bản và tạo lại ảnh
.venv/bin/python demo.py
```

---

## 2. Trả lời câu hỏi

### Câu 1. Đăng ký 1 môn: Email, Học phí, Thời khóa biểu có đều nhận được thông báo không?

**Có, cả ba đều nhận.** Đăng ký publish vào exchange kiểu **fanout**. Mỗi chương trình có queue riêng (`email`, `hoc_phi`, `thoi_khoa_bieu`) bind vào exchange đó. Fanout chép thông báo vào **mọi** queue đã bind, nên cả 3 bên nhận cùng thông báo (cùng mã `tb=122a2d17`). Đây là mô hình publish/subscribe.

![Câu 1](screenshots/cau1.png)

### Câu 2. Nếu cả 3 chương trình cùng đọc một hàng đợi thì chuyện gì xảy ra? Vì sao?

**Mỗi thông báo chỉ đến tay một chương trình**, không phải cả ba. Ảnh: gửi 6 thông báo, Email nhận 2, Học phí nhận 2, TKB nhận 2. Mỗi bên thiếu 4/6 thông báo: SV001 đăng ký 3 môn nhưng chỉ bị tính học phí 1 môn, và TKB cũng chỉ có 1 môn.

**Vì sao:** trong RabbitMQ, mỗi message trong một queue chỉ giao cho **một** consumer. Khi nhiều consumer cùng đọc một queue, broker chia lần lượt (round-robin). Đây là mô hình *competing consumers*, dùng để **chia tải** giữa các bản sao của *cùng một* chương trình. Các chương trình *khác nhau* cần nhận đủ thì phải dùng queue riêng (như câu 1).

![Câu 2](screenshots/cau2.png)

### Câu 3. Tắt Học phí, đăng ký 5 môn rồi bật lại: Học phí có nhận đủ 5 không? Nếu mất thì sửa thế nào?

Câu trả lời **tùy cách khai báo queue**:

- **Bản lỗi** (`--tam`, queue tạm `exclusive`/auto-delete): queue bị xóa ngay khi Học phí tắt. Fanout không còn queue nào để chép vào nên **mất cả 5 thông báo**. Bật lại thì nhận 0/5.

  ![Câu 3 lỗi](screenshots/cau3a.png)

- **Bản sửa** (mặc định): cần cả 3 điều kiện sau.
  1. **Queue durable** (`queue_declare(durable=True)`, tên cố định): queue vẫn còn khi consumer tắt, thông báo tích lại trong queue (`messages = 5, consumers = 0`).
  2. **Message persistent** (`delivery_mode=Persistent`): thông báo được ghi xuống đĩa. Ảnh chụp cho thấy **restart cả broker** mà vẫn còn 5 thông báo.
  3. **Ack thủ công** (`auto_ack=False`, gọi `basic_ack` *sau khi* đã cộng tiền và lưu file): nếu Học phí sập giữa chừng, thông báo chưa ack sẽ được giao lại, không bị mất.

  Bật lại Học phí thì nhận **đủ 5/5**, tổng 7.500.000đ.

  ![Câu 3 sửa](screenshots/cau3b.png)

> Lưu ý: queue phải được tạo và bind **trước** khi có thông báo đầu tiên, tức là chạy consumer ít nhất một lần hoặc khai báo queue lúc deploy. Fanout không lưu lại thông báo cho queue chưa tồn tại.

### Câu 4. Muốn thêm chương trình Thống kê sĩ số từng môn, có phải sửa chương trình Đăng ký không?

**Không.** Đăng ký chỉ biết publish vào exchange `dang_ky_mon`. Nó không biết ai nhận và có bao nhiêu bên nhận. Chương trình mới `thong_ke.py` chỉ cần tạo queue `thong_ke` riêng rồi bind vào exchange có sẵn là tự nhận được mọi thông báo. Ảnh: `dang_ky.py` không đổi, `thong_ke` xuất hiện thêm trong `list_bindings` và đếm đúng sĩ số (INT3105=3, INT3306=1, MAT1093=1). Đây là lợi ích **loose coupling** của pub/sub: thêm bên nhận không ảnh hưởng bên gửi (Open/Closed).

![Câu 4](screenshots/cau4.png)

### Câu 5. Một thông báo bị gửi 2 lần: học phí có bị cộng 2 lần không? Sửa thế nào?

**Có, nếu không chống trùng.** RabbitMQ chỉ đảm bảo *at-least-once*. Trùng có thể đến từ publisher gửi lại (`gui-lai`), hoặc từ broker giao lại khi consumer đã xử lý xong nhưng sập trước khi kịp ack. Với `--no-dedup`, cùng mã `18e26179` bị cộng 2 lần, thành 3.000.000đ thay vì 1.500.000đ.

![Câu 5 lỗi](screenshots/cau5a.png)

**Sửa: làm consumer idempotent bằng mã riêng của thông báo.**
- Mỗi thông báo có `ma_thong_bao` duy nhất. Khi gửi lại, Đăng ký **giữ nguyên mã cũ**, không sinh mã mới.
- Học phí lưu tập mã đã xử lý. Gặp mã đã có thì bỏ qua (vẫn ack để xóa khỏi queue).
- Tập mã được lưu **cùng lúc** với tổng tiền (`hoc_phi_state.json`) và **trước khi ack**, nên restart vẫn nhớ. Trong hệ thật thì dùng DB: `INSERT` mã thông báo vào bảng có `UNIQUE`, chung một transaction với việc cộng tiền.

Kết quả: gửi lại 2 lần, kể cả sau khi restart Học phí, tổng vẫn đúng 1.500.000đ.

![Câu 5 sửa](screenshots/cau5b.png)

---

## 3. Tóm tắt khái niệm

| Khái niệm | Tác dụng | Trong code |
|---|---|---|
| Fanout exchange | 1 thông báo → mọi queue đã bind (pub/sub) | `common.py` `exchange_declare(..., "fanout")` |
| Queue riêng / queue chung | Riêng: ai cũng nhận đủ. Chung: chia tải, mỗi msg 1 người | `run_consumer(name)` / `--queue` |
| Queue durable | Queue sống qua khi consumer tắt và broker restart | `queue_declare(durable=True)` |
| Message persistent | Message ghi đĩa, sống qua broker restart | `delivery_mode=Persistent` |
| Manual ack | Chỉ xóa msg khi đã xử lý xong; sập thì giao lại | `auto_ack=False` + `basic_ack` sau `handle` |
| Idempotent consumer | Chống xử lý trùng (at-least-once) | `hoc_phi.py` tập `da_xu_ly` |
