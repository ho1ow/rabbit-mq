"""Chương trình Thống kê sĩ số từng môn (câu 4) – thêm mới, KHÔNG sửa Đăng ký.
Chỉ cần tạo queue riêng và bind vào exchange có sẵn."""
from collections import Counter

from common import run_consumer

si_so = Counter()


def handle(msg):
    si_so[msg["ma_mon"]] += 1
    bang = ", ".join(f"{m}={n}" for m, n in sorted(si_so.items()))
    print(f"[Thống kê] sĩ số: {bang} [tb={msg['ma_thong_bao']}]", flush=True)


if __name__ == "__main__":
    run_consumer("thong_ke", handle)
