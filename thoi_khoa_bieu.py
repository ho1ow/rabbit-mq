"""Chương trình Thời khóa biểu: thêm môn vào TKB của SV, in danh sách môn."""
from collections import defaultdict

from common import run_consumer

tkb = defaultdict(list)


def handle(msg):
    tkb[msg["ma_sv"]].append(msg["ma_mon"])
    print(
        f"[TKB] SV {msg['ma_sv']} thêm {msg['ma_mon']} → danh sách môn: "
        f"{', '.join(tkb[msg['ma_sv']])} [tb={msg['ma_thong_bao']}]",
        flush=True,
    )


if __name__ == "__main__":
    run_consumer("thoi_khoa_bieu", handle)
