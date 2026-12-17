"""Chạy tự động 5 kịch bản trả lời câu hỏi và chụp lại output thành ảnh PNG
(mỗi khung = một cửa sổ terminal). Ảnh lưu ở screenshots/.

    python demo.py          # cần RabbitMQ chạy ở localhost:5672
"""
import signal
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
PY = sys.executable
OUT = ROOT / "screenshots"
OUT.mkdir(exist_ok=True)
CONTAINER = "rabbitmq-dkm"
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 15)
FONT_B = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 15)


# ---------- tiện ích chạy tiến trình ----------
class Term:
    """Một 'cửa sổ terminal': ghi lại lệnh đã gõ và output."""

    def __init__(self, title):
        self.title, self.lines, self.proc = title, [], None

    def start(self, *args):
        self.lines.append(f"$ python {' '.join(args)}")
        self.proc = subprocess.Popen([PY, "-u", *args], cwd=ROOT, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True)
        time.sleep(1.2)

    def stop(self):
        self.proc.send_signal(signal.SIGINT)
        out, _ = self.proc.communicate(timeout=10)
        self.lines += [l for l in out.splitlines() if l.strip()]
        self.lines.append("^C")

    def run(self, *args):
        self.lines.append(f"$ python {' '.join(args)}")
        r = subprocess.run([PY, *args], cwd=ROOT, capture_output=True, text=True)
        self.lines += [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]

    def sh(self, cmd, show=None):
        self.lines.append(f"$ {show or cmd}")
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        self.lines += [l for l in r.stdout.splitlines() if l.strip()]

    def note(self, text):
        self.lines.append(f"# {text}")


def rabbitctl(args):
    return f"docker exec {CONTAINER} rabbitmqctl {args}"


def reset():
    for q in ["email", "hoc_phi", "thoi_khoa_bieu", "thong_ke", "chung"]:
        subprocess.run(rabbitctl(f"delete_queue {q}"), shell=True, capture_output=True)
    for f in ["hoc_phi_state.json", "da_gui.jsonl"]:
        (ROOT / f).unlink(missing_ok=True)


def last_id():
    return (ROOT / "da_gui.jsonl").read_text().splitlines()[-1].split('"ma_thong_bao": "')[1][:8]


# ---------- vẽ ảnh ----------
COLORS = {"$": (120, 220, 120), "#": (130, 160, 255), "^": (200, 120, 120)}


def render(name, caption, terms):
    W, PAD, LH = 1250, 14, 20
    heights = [44 + LH * max(1, len(t.lines)) + PAD for t in terms]
    H = 50 + sum(heights) + PAD * (len(terms) + 1)
    img = Image.new("RGB", (W, H), (245, 245, 245))
    d = ImageDraw.Draw(img)
    d.text((PAD, 15), caption, font=FONT_B, fill=(30, 30, 30))
    y = 50
    for t, h in zip(terms, heights):
        d.rounded_rectangle((PAD, y, W - PAD, y + h), 8, fill=(30, 32, 40))
        d.rounded_rectangle((PAD, y, W - PAD, y + 30), 8, fill=(60, 63, 75))
        d.rectangle((PAD, y + 22, W - PAD, y + 30), fill=(60, 63, 75))
        for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
            d.ellipse((PAD + 12 + i * 20, y + 9, PAD + 24 + i * 20, y + 21), fill=c)
        d.text((PAD + 90, y + 7), t.title, font=FONT_B, fill=(230, 230, 230))
        ty = y + 40
        for line in t.lines:
            col = COLORS.get(line[:1], (225, 225, 225))
            d.text((PAD + 14, ty), line.expandtabs(16)[:130], font=FONT, fill=col)
            ty += LH
        y += h + PAD
    img.save(OUT / name)
    print(f"đã lưu screenshots/{name}")


# ---------- các kịch bản ----------
def cau1():
    reset()
    e, h, t, p = Term("Terminal 1 – Email"), Term("Terminal 2 – Học phí"), \
        Term("Terminal 3 – Thời khóa biểu"), Term("Terminal 4 – Đăng ký")
    e.start("email_sv.py"); h.start("hoc_phi.py"); t.start("thoi_khoa_bieu.py")
    p.run("dang_ky.py", "gui", "SV001", "INT3105", "3")
    time.sleep(1.5)
    p.sh(rabbitctl("list_bindings source_name destination_name") + " | grep dang_ky_mon",
         "rabbitmqctl list_bindings | grep dang_ky_mon")
    for x in (e, h, t):
        x.stop()
    render("cau1.png", "Câu 1 – Đăng ký 1 môn: cả Email, Học phí, TKB đều nhận (fanout exchange, mỗi bên 1 queue)",
           [p, e, h, t])


def cau2():
    reset()
    e, h, t, p = Term("Terminal 1 – Email (--queue chung)"), Term("Terminal 2 – Học phí (--queue chung)"), \
        Term("Terminal 3 – Thời khóa biểu (--queue chung)"), Term("Terminal 4 – Đăng ký")
    e.start("email_sv.py", "--queue", "chung"); h.start("hoc_phi.py", "--queue", "chung")
    t.start("thoi_khoa_bieu.py", "--queue", "chung")
    for sv, mon in [("SV001", "INT3105"), ("SV001", "INT3306"), ("SV001", "INT2208"),
                    ("SV002", "INT3105"), ("SV002", "MAT1093"), ("SV002", "INT3110")]:
        p.run("dang_ky.py", "gui", sv, mon, "3")
    time.sleep(2)
    for x in (e, h, t):
        x.stop()
    render("cau2.png", "Câu 2 – 3 chương trình cùng đọc 1 queue: mỗi thông báo chỉ tới 1 bên (round-robin, competing consumers)",
           [p, e, h, t])


def cau3():
    # 3a: bản lỗi – queue tạm
    reset()
    h, p = Term("Terminal 1 – Học phí (queue TẠM)"), Term("Terminal 2 – Đăng ký")
    h.start("hoc_phi.py", "--tam"); h.stop()
    h.note("Học phí đã TẮT – đăng ký 5 môn")
    for i, mon in enumerate(["INT3105", "INT3306", "INT2208", "MAT1093", "INT3110"]):
        p.run("dang_ky.py", "gui", "SV001", mon, "3")
    h.note("Bật lại Học phí")
    h.start("hoc_phi.py", "--tam"); time.sleep(1.5); h.stop()
    render("cau3a.png", "Câu 3 (lỗi) – Queue tạm/exclusive: tắt Học phí, đăng ký 5 môn, bật lại → nhận 0/5 (mất hết)",
           [h, p])

    # 3b: bản sửa – durable + persistent + manual ack
    reset()
    h, p, r = Term("Terminal 1 – Học phí (queue durable)"), Term("Terminal 2 – Đăng ký"), \
        Term("Terminal 3 – RabbitMQ")
    h.start("hoc_phi.py"); h.stop()
    h.note("Học phí đã TẮT – đăng ký 5 môn")
    for mon in ["INT3105", "INT3306", "INT2208", "MAT1093", "INT3110"]:
        p.run("dang_ky.py", "gui", "SV001", mon, "3")
    r.sh(rabbitctl("list_queues name durable messages consumers") + " | grep hoc_phi",
         "rabbitmqctl list_queues name durable messages consumers | grep hoc_phi")
    r.note("Restart cả broker để kiểm tra message persistent")
    r.sh(f"docker restart {CONTAINER} >/dev/null && sleep 8 && " + rabbitctl("await_startup") + " >/dev/null && "
         + rabbitctl("list_queues name durable messages") + " | grep hoc_phi",
         "docker restart rabbitmq && rabbitmqctl list_queues name durable messages | grep hoc_phi")
    h.note("Bật lại Học phí")
    h.start("hoc_phi.py"); time.sleep(2); h.stop()
    render("cau3b.png", "Câu 3 (sửa) – Queue durable + message persistent + manual ack: bật lại → nhận đủ 5/5",
           [h, p, r])


def cau4():
    reset()
    k, p, r = Term("Terminal 1 – Thống kê sĩ số (chương trình MỚI)"), Term("Terminal 2 – Đăng ký (KHÔNG sửa)"), \
        Term("Terminal 3 – kiểm tra")
    r.sh("ls -l --time-style=+%H:%M dang_ky.py common.py thong_ke.py | awk '{print $6, $7}'")
    k.start("thong_ke.py")
    for sv, mon in [("SV001", "INT3105"), ("SV002", "INT3105"), ("SV003", "INT3105"),
                    ("SV001", "INT3306"), ("SV002", "MAT1093")]:
        p.run("dang_ky.py", "gui", sv, mon, "3")
    time.sleep(1.5)
    k.stop()
    r.sh(rabbitctl("list_bindings source_name destination_name") + " | grep dang_ky_mon",
         "rabbitmqctl list_bindings | grep dang_ky_mon")
    render("cau4.png", "Câu 4 – Thêm Thống kê sĩ số: chỉ tạo queue mới bind vào exchange, không sửa Đăng ký",
           [k, p, r])


def cau5():
    reset()
    h, p = Term("Terminal 1 – Học phí --no-dedup (bản lỗi)"), Term("Terminal 2 – Đăng ký")
    h.start("hoc_phi.py", "--no-dedup")
    p.run("dang_ky.py", "gui", "SV001", "INT3105", "3")
    ma = last_id()
    p.run("dang_ky.py", "gui-lai", ma)
    time.sleep(1.5); h.stop()
    render("cau5a.png", "Câu 5 (lỗi) – Thông báo gửi 2 lần, không chống trùng → học phí bị cộng 2 lần (3.000.000đ thay vì 1.500.000đ)",
           [h, p])

    reset()
    h, p = Term("Terminal 1 – Học phí (chống trùng theo mã thông báo)"), Term("Terminal 2 – Đăng ký")
    h.start("hoc_phi.py")
    p.run("dang_ky.py", "gui", "SV001", "INT3105", "3")
    ma = last_id()
    p.run("dang_ky.py", "gui-lai", ma)
    time.sleep(1.5); h.stop()
    h.note("Restart Học phí rồi gửi lại lần nữa – tập mã đã xử lý được lưu xuống file")
    h.start("hoc_phi.py")
    p.run("dang_ky.py", "gui-lai", ma)
    time.sleep(1.5); h.stop()
    render("cau5b.png", "Câu 5 (sửa) – Idempotent consumer: nhớ mã thông báo đã xử lý → bỏ qua bản trùng",
           [h, p])


if __name__ == "__main__":
    for f in (cau1, cau2, cau3, cau4, cau5):
        f()
    reset()
