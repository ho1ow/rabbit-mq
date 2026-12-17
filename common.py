"""Cấu hình RabbitMQ dùng chung cho cả 4 chương trình.

Kiến trúc: publish/subscribe qua một fanout exchange.
    dang_ky.py ──► exchange "dang_ky_mon" (fanout, durable)
                        ├──► queue "email"       ──► email.py
                        ├──► queue "hoc_phi"     ──► hoc_phi.py
                        ├──► queue "thoi_khoa_bieu" ──► thoi_khoa_bieu.py
                        └──► queue "thong_ke"    ──► thong_ke.py  (thêm sau, câu 4)
Mỗi chương trình nhận có queue RIÊNG nên đều nhận được mọi thông báo.
"""
import json
import os
import sys

import pika

EXCHANGE = "dang_ky_mon"
HOST = os.environ.get("RABBIT_HOST", "localhost")


def connect():
    conn = pika.BlockingConnection(pika.ConnectionParameters(host=HOST))
    ch = conn.channel()
    # exchange durable: sống sót khi broker restart
    ch.exchange_declare(exchange=EXCHANGE, exchange_type="fanout", durable=True)
    return conn, ch


def run_consumer(name, handle, argv=None):
    """Chạy một consumer.

    Mặc định: queue durable tên `name` + manual ack  -> không mất thông báo.
    --tam      : queue tạm (exclusive, auto-delete)  -> tắt là mất (câu 3, bản lỗi)
    --queue X  : đọc chung queue X với chương trình khác (câu 2)
    """
    argv = sys.argv[1:] if argv is None else argv
    conn, ch = connect()

    if "--tam" in argv:
        q = ch.queue_declare(queue="", exclusive=True).method.queue
        mode = "queue TẠM (exclusive) – tắt là mất"
    else:
        queue = argv[argv.index("--queue") + 1] if "--queue" in argv else name
        ch.queue_declare(queue=queue, durable=True)
        q = queue
        mode = f"queue durable '{q}'"
    ch.queue_bind(exchange=EXCHANGE, queue=q)

    ch.basic_qos(prefetch_count=1)

    def on_message(channel, method, props, body):
        msg = json.loads(body)
        handle(msg)
        # ack thủ công: chỉ xác nhận SAU KHI xử lý xong
        channel.basic_ack(delivery_tag=method.delivery_tag)

    ch.basic_consume(queue=q, on_message_callback=on_message, auto_ack=False)
    print(f"[{name}] đang chờ thông báo ({mode}). Ctrl+C để thoát.", flush=True)
    try:
        ch.start_consuming()
    except KeyboardInterrupt:
        print(f"\n[{name}] tắt.")
        conn.close()
