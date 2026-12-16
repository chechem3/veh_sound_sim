"""计划 pc_gui_dashboard 的选型探针（只量不改）：PySide6 画一块仪表盘要多久、会不会把声音流挤出台词。

在仓库根目录运行（依赖见同目录 README.md）：
    python probe_pyside.py paint offscreen        离屏平台：量每帧耗时并抓图（验证 offscreen 有没有字体）
    python probe_pyside.py paint hidden           真平台 + 窗口不上屏：量每帧耗时并抓图
    python probe_pyside.py audio 20 heavy 60 0.005   真实声音流 + 真实模型 20 s；界面负载 heavy/none，
                                                    定时器 60 次/s（0 = 尽可能快），线程切换间隔 0.005 s
"""
import math
import os
import sys
import time
from pathlib import Path

cmd = sys.argv[1]
if cmd == "paint" and sys.argv[2] == "offscreen":
    os.environ["QT_QPA_PLATFORM"] = "offscreen"

import numpy as np
import PySide6
from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import Qt, QRectF, QTimer, QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QApplication, QWidget

W, H = 1280, 720
N_TRAIL, N_SERIES = 600, 600
FG = QColor("#e6e6e6")
DIM = QColor("#8a8a8a")
ROOT = Path.cwd()  # 仓库根目录
OUT = ROOT / "build" / "plan_probe"


def gauge(p, cx, cy, radius, frac, red_from, title, majors):
    """转速表/车速表：刻度、数字、红区弧、指针。frac 是当前值占满量程的比例。"""
    start, span = 225.0, 270.0  # 从左下起，顺时针 270°
    rect = QRectF(cx - radius, cy - radius, 2 * radius, 2 * radius)
    p.setPen(QPen(QColor("#2a2a2a"), 14))
    p.drawArc(rect, int(-start * 16), int(-span * 16))
    p.setPen(QPen(QColor("#c62828"), 14))
    p.drawArc(rect, int((-(start + span * red_from)) * 16), int(-span * (1 - red_from) * 16))
    for i in range(majors * 5 + 1):
        f = i / (majors * 5)
        ang = math.radians(start + span * f)
        major = i % 5 == 0
        r0 = radius - (22 if major else 12)
        p.setPen(QPen(FG if major else DIM, 2 if major else 1))
        p.drawLine(QPointF(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
                   QPointF(cx + (radius - 8) * math.cos(ang), cy + (radius - 8) * math.sin(ang)))
        if major:
            p.drawText(
                QRectF(cx + (radius - 62) * math.cos(ang) - 30, cy + (radius - 62) * math.sin(ang) - 14, 60, 28),
                Qt.AlignCenter, str(int(f * majors)),
            )
    ang = math.radians(start + span * frac)
    p.setPen(QPen(QColor("#ff5252"), 4))
    p.drawLine(QPointF(cx, cy), QPointF(cx + (radius - 40) * math.cos(ang), cy + (radius - 40) * math.sin(ang)))
    p.setPen(QPen(FG))
    p.drawText(QRectF(cx - 100, cy + 30, 200, 30), Qt.AlignCenter, title)


def bar(p, x, y, w, h, frac, label):
    p.setPen(QPen(DIM, 1))
    p.setBrush(QtCore.Qt.NoBrush)
    p.drawRect(QRectF(x, y, w, h))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#43a047" if frac >= 0 else "#1e88e5"))
    f = max(-1.0, min(1.0, frac))
    if f >= 0:
        p.drawRect(QRectF(x + w / 2, y + h * (1 - f), w / 2, h * f))
    else:
        p.drawRect(QRectF(x + w / 2 + w * f / 2, y, w * (-f) / 2, h))
    p.setPen(QPen(FG))
    p.drawText(QRectF(x, y + h + 4, w, 20), Qt.AlignCenter, label)


class Dash(QWidget):
    """画的内容和真仪表盘一个量级：两个表、三根踏板条、俯视车+轨迹、三条曲线、G 值圆、12 行文字。
    布局是随手摆的，只用来量耗时，不是界面草图。"""

    def __init__(self):
        super().__init__()
        self.setFixedSize(W, H)
        t = np.arange(N_TRAIL)
        self.trail = list(zip(330 + 190 * np.sin(t * 0.012), 560 - t * 0.55))
        self.series = [np.sin(np.arange(N_SERIES) / 14.0 + k) * 0.5 + 0.5 for k in range(3)]
        self.frame = 0
        self.paint_ms = []

    def paintEvent(self, ev):
        t0 = time.perf_counter()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        p.setFont(QFont("Microsoft YaHei UI", 11))
        p.fillRect(self.rect(), QColor("#141414"))
        rpm = (self.frame * 37) % 7200
        gauge(p, 210, 210, 180, rpm / 7200, 6300 / 7200, "转速 r/min", 7)
        gauge(p, 590, 210, 180, (rpm * 0.03) % 1.0, 1.0, "车速 km/h", 12)
        p.setPen(QPen(FG))
        p.drawText(QRectF(800, 60, 200, 200), Qt.AlignCenter, f"D{(self.frame // 300) % 5 + 1}")
        p.drawText(QRectF(800, 250, 300, 30), Qt.AlignCenter, "挡位 自动 ｜ 沥青 ｜ 滑移 0.42")
        bar(p, 1000, 330, 40, 260, math.sin(self.frame * 0.05), "油门")
        bar(p, 1070, 330, 40, 260, math.cos(self.frame * 0.03), "刹车")
        bar(p, 1140, 330, 40, 260, math.sin(self.frame * 0.02), "转向")
        # 俯视车 + 轨迹
        p.setPen(QPen(QColor("#4fc3f7"), 2))
        p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in self.trail]))
        p.setPen(QPen(FG, 2))
        p.setBrush(QColor("#37474f"))
        p.drawRect(QRectF(300, 540, 60, 110))
        for wx, wy in ((286, 550), (354, 550), (286, 615), (354, 615)):
            p.drawRect(QRectF(wx, wy, 14, 30))
        p.setPen(QPen(QColor("#ffca28"), 3))
        p.drawLine(QPointF(330, 595),
                   QPointF(330 + 60 * math.sin(self.frame * 0.03), 595 + 60 * math.cos(self.frame * 0.03)))
        # 三条曲线
        for k, s in enumerate(self.series):
            pts = [QPointF(800 + 2.2 * i, 480 + 60 - 60 * float(np.roll(s, self.frame)[i]))
                   for i in range(0, N_SERIES, 4)]
            p.setPen(QPen([QColor("#66bb6a"), QColor("#ffa726"), QColor("#ef5350")][k], 1.5))
            p.drawPolyline(QPolygonF(pts))
        # G 值圆
        p.setPen(QPen(DIM, 1))
        p.setBrush(QtCore.Qt.NoBrush)
        p.drawEllipse(QRectF(980, 440, 180, 180))
        p.setBrush(QColor("#ffca28"))
        p.setPen(Qt.NoPen)
        gx = 1070 + 80 * math.cos(self.frame * 0.07)
        gy = 530 + 80 * math.sin(self.frame * 0.11)
        p.drawEllipse(QPointF(gx, gy), 7, 7)
        p.setFont(QFont("Microsoft YaHei UI", 10))
        p.setPen(QPen(DIM))
        for i in range(12):
            p.drawText(QRectF(800 + (i % 3) * 160, 640 + (i // 3) * 26, 160, 24), Qt.AlignLeft,
                       f"FL {i * 10 + self.frame % 100:4d} N  κ {math.sin(i + self.frame * 0.01):+.2f}")
        del p
        self.paint_ms.append((time.perf_counter() - t0) * 1000.0)
        self.frame += 1


def summarize(name, xs):
    xs = sorted(xs)
    k = len(xs)
    print(f"{name}: n={k} p50={xs[k // 2]:.2f} p99={xs[min(k - 1, int(k * 0.99))]:.2f} max={xs[-1]:.2f}")


if cmd == "paint":
    print(f"PySide6 {PySide6.__version__} Qt {QtCore.qVersion()} Python {sys.version.split()[0]}")
    app = QApplication(sys.argv)
    w = Dash()
    if sys.argv[2] == "offscreen":
        w.resize(W, H)
    else:
        w.setAttribute(Qt.WA_DontShowOnScreen, True)
        w.show()
    img = QtGui.QImage(W, H, QtGui.QImage.Format_ARGB32_Premultiplied)
    for _ in range(30):  # 预热（字体、路径缓存）
        w.render(img)
    w.paint_ms.clear()
    t0 = time.perf_counter()
    for _ in range(300):
        w.render(img)
    render_ms = (time.perf_counter() - t0) / 300 * 1000
    summarize("paintEvent (ms)", w.paint_ms)
    print(f"整帧 render 到 QImage: {render_ms:.2f} ms → 上限约 {1000 / render_ms:.0f} fps（单帧串行）")
    OUT.mkdir(parents=True, exist_ok=True)
    png = OUT / f"frame_{sys.argv[2]}.png"
    w.grab().save(str(png))
    print("已存", png)
    sys.exit(0)

# ---- 音频探针：真实声音流 + 真实模型，发动机不着火（输出静音），界面线程按指定负载刷 ----
if not (ROOT / "host-pc" / "vehsound_host").is_dir():
    sys.exit("请在仓库根目录运行")
seconds = float(sys.argv[2])
load = sys.argv[3]            # heavy | none
fps = float(sys.argv[4])      # 0 = 尽可能快
sys.setswitchinterval(float(sys.argv[5]))
sys.path.insert(0, str(ROOT / "host-pc"))
from vehsound_host.audio import AudioOutput  # noqa: E402
from vehsound_host.binding import VehModelCore, VehSoundCore, preset_from_file  # noqa: E402
from vehsound_host.input import ModelInput  # noqa: E402
from vehsound_host.main import (  # noqa: E402
    DEFAULT_DLL, DEFAULT_MODEL_DLL, load_skid_sample, model_config, model_preset,
)


class TimedAudio(AudioOutput):
    def __init__(self, *a, **k):
        self.cb = []
        super().__init__(*a, **k)

    def _callback(self, out, frames, time_info, status):
        t0 = time.perf_counter()
        super()._callback(out, frames, time_info, status)
        self.cb.append((time.perf_counter() - t0) * 1000)


sound = VehSoundCore(str(DEFAULT_DLL))
sound.set_skid_sample(load_skid_sample(ROOT / "assets" / "tires_squal_loop.wav"))
preset = model_preset(preset_from_file(ROOT / "host-pc" / "presets" / "default.json"))
sound.set_preset(preset)
model = VehModelCore(str(DEFAULT_MODEL_DLL))
assert model.init(model_config(preset)) == 0
source = ModelInput(model)  # running=False：引擎层、路噪、滑胎层全静音，回调工作量与真实一致
audio = TimedAudio(sound, source)
audio.start()

app = QApplication(sys.argv)
w = Dash()
w.setAttribute(Qt.WA_DontShowOnScreen, True)
w.show()
ticks = [0]
t_start = time.perf_counter()


def tick():
    ticks[0] += 1
    if load == "heavy":
        w.update()  # 整块仪表盘重画


timer = QTimer()
timer.timeout.connect(tick)
timer.start(0 if fps == 0 else int(1000 / fps))
QtCore.QTimer.singleShot(int(seconds * 1000), app.quit)
app.exec()
elapsed = time.perf_counter() - t_start
audio.stop()
print(f"负载={load} 定时器={'尽快' if fps == 0 else f'{fps:.0f} fps'} switch={sys.getswitchinterval()} 时长={elapsed:.1f}s")
print(f"界面：定时器 {ticks[0] / elapsed:.1f} 次/s；实际重画 {len(w.paint_ms) / elapsed:.1f} 帧/s")
if w.paint_ms:
    summarize("paintEvent (ms)", w.paint_ms)
summarize("音频回调 (ms)", audio.cb)
print(f"underrun={audio.underruns} 渲染错误={audio.render_errors} 块数={len(audio.cb)} "
      f"流延迟={audio.latency_seconds() * 1000:.1f} ms")
