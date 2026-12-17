"""Chương trình Học phí: cộng số tín chỉ × đơn giá, in tổng tiền mỗi SV.

    python hoc_phi.py [--don-gia 500000] [--no-dedup] [--tam] [--queue X]

--no-dedup : tắt chống trùng (để tái hiện lỗi câu 5).
Trạng thái (tổng tiền + các mã thông báo đã xử lý) lưu ở hoc_phi_state.json.
"""
import json
import sys
from pathlib import Path

from common import run_consumer

argv = sys.argv[1:]
DON_GIA = int(argv[argv.index("--don-gia") + 1]) if "--don-gia" in argv else 500_000
DEDUP = "--no-dedup" not in argv
STATE = Path(__file__).with_name("hoc_phi_state.json")

state = json.loads(STATE.read_text()) if STATE.exists() else {"tong": {}, "da_xu_ly": []}
da_xu_ly = set(state["da_xu_ly"])


def save():
    state["da_xu_ly"] = sorted(da_xu_ly)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2))


def handle(msg):
    ma = msg["ma_thong_bao"]
    if DEDUP and ma in da_xu_ly:  # idempotent consumer
        print(f"[Học phí] BỎ QUA thông báo trùng {ma} (đã xử lý rồi)", flush=True)
        return
    tien = msg["so_tin_chi"] * DON_GIA
    sv = msg["ma_sv"]
    state["tong"][sv] = state["tong"].get(sv, 0) + tien
    da_xu_ly.add(ma)
    save()  # lưu xong mới ack (ack nằm trong run_consumer, sau handle)
    print(
        f"[Học phí] SV {sv} + {msg['ma_mon']}: {msg['so_tin_chi']} TC × {DON_GIA:,} = {tien:,}đ"
        f" → TỔNG {state['tong'][sv]:,}đ [tb={ma}]",
        flush=True,
    )


if __name__ == "__main__":
    print(f"[Học phí] đơn giá {DON_GIA:,}đ/TC, chống trùng: {'BẬT' if DEDUP else 'TẮT'}")
    run_consumer("hoc_phi", handle)
