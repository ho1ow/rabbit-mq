"""Chương trình Email: in "Đã gửi email cho SV..." cho mỗi thông báo."""
from common import run_consumer


def handle(msg):
    print(
        f"[Email] Đã gửi email cho SV {msg['ma_sv']}: đăng ký môn {msg['ma_mon']} "
        f"({msg['so_tin_chi']} TC) thành công. [tb={msg['ma_thong_bao']}]",
        flush=True,
    )


if __name__ == "__main__":
    run_consumer("email", handle)
