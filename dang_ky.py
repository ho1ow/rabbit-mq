"""Chương trình Đăng ký: gửi thông báo khi SV đăng ký môn; gửi lại được thông báo cũ.

Dùng:
    python dang_ky.py gui <ma_sv> <ma_mon> <so_tin_chi>
    python dang_ky.py gui-lai <ma_thong_bao>      # gửi lại đúng thông báo cũ (cùng mã)
    python dang_ky.py ds                          # liệt kê thông báo đã gửi
"""
import json
import sys
import uuid
from pathlib import Path

import pika

from common import EXCHANGE, connect

LOG = Path(__file__).with_name("da_gui.jsonl")  # lưu thông báo đã gửi để gửi lại


def publish(msg):
    conn, ch = connect()
    ch.basic_publish(
        exchange=EXCHANGE,
        routing_key="",
        body=json.dumps(msg, ensure_ascii=False),
        properties=pika.BasicProperties(
            delivery_mode=pika.DeliveryMode.Persistent,  # message persistent
            message_id=msg["ma_thong_bao"],
            content_type="application/json",
        ),
    )
    conn.close()
    print(f"[Đăng ký] đã gửi: {json.dumps(msg, ensure_ascii=False)}")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == "gui":
        ma_sv, ma_mon, tin_chi = sys.argv[2], sys.argv[3], int(sys.argv[4])
        msg = {
            "ma_thong_bao": uuid.uuid4().hex[:8],
            "ma_sv": ma_sv,
            "ma_mon": ma_mon,
            "so_tin_chi": tin_chi,
        }
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(msg, ensure_ascii=False) + "\n")
        publish(msg)
    elif cmd == "gui-lai":
        ma = sys.argv[2]
        for line in LOG.read_text(encoding="utf-8").splitlines():
            msg = json.loads(line)
            if msg["ma_thong_bao"] == ma:
                print("[Đăng ký] GỬI LẠI thông báo cũ")
                publish(msg)
                return
        print(f"Không tìm thấy thông báo {ma}")
    elif cmd == "ds":
        if LOG.exists():
            print(LOG.read_text(encoding="utf-8"), end="")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
