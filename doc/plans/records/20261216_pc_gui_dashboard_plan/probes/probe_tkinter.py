"""计划 pc_gui_dashboard 的选型探针（只量不改）：零依赖的 tkinter 画同类仪表盘，每帧要多久。

在仓库根目录用项目 .venv 运行：.venv\\Scripts\\python <本文件>
窗口放到所有屏幕之外（+8000+4000），不会出现在屏幕上。结果见同目录 README.md。
"""
import math
import sys
import time
import tkinter as tk

W, H = 1280, 720
N_TRAIL, N_SERIES = 600, 600

root = tk.Tk()
root.overrideredirect(True)
root.geometry(f"{W}x{H}+8000+4000")
cv = tk.Canvas(root, width=W, height=H, bg="#141414", highlightthickness=0)
cv.pack()
FG, DIM, RED = "#e6e6e6", "#8a8a8a", "#c62828"


def static_ticks(cx, cy, radius, majors, red_from):
    start, span = 225.0, 270.0
    cv.create_arc(cx - radius, cy - radius, cx + radius, cy + radius, start=-start - span, extent=span,
                  style="arc", width=14, outline="#2a2a2a")
    cv.create_arc(cx - radius, cy - radius, cx + radius, cy + radius, start=-start - span, extent=span * red_from,
                  style="arc", width=14, outline=RED)
    for i in range(majors * 5 + 1):
        f = i / (majors * 5)
        ang = math.radians(start + span * f)
        major = i % 5 == 0
        r0 = radius - (22 if major else 12)
        cv.create_line(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                       cx + (radius - 8) * math.cos(ang), cy + (radius - 8) * math.sin(ang),
                       fill=FG if major else DIM, width=2 if major else 1)
        if major:
            cv.create_text(cx + (radius - 62) * math.cos(ang), cy + (radius - 62) * math.sin(ang),
                           text=str(int(f * majors)), fill=FG, font=("Microsoft YaHei UI", 11))


static_ticks(210, 210, 180, 7, 6300 / 7200)
static_ticks(590, 210, 180, 12, 1.0)
for x, label in ((1000, "油门"), (1070, "刹车"), (1140, "转向")):
    cv.create_rectangle(x, 330, x + 40, 590, outline=DIM)
    cv.create_text(x + 20, 604, text=label, fill=FG, font=("Microsoft YaHei UI", 11))
cv.create_text(900, 150, text="D3", fill=FG, font=("Microsoft YaHei UI", 48))
cv.create_text(950, 265, text="挡位 自动 ｜ 沥青 ｜ 滑移 0.42", fill=FG, font=("Microsoft YaHei UI", 11))
cv.create_oval(980, 440, 1160, 620, outline=DIM)

needle_rpm = cv.create_line(210, 210, 210, 30, fill="#ff5252", width=4)
needle_spd = cv.create_line(590, 210, 590, 30, fill="#ff5252", width=4)
value_rpm = cv.create_text(210, 245, text="0", fill=FG, font=("Microsoft YaHei UI", 14))
value_spd = cv.create_text(590, 245, text="0", fill=FG, font=("Microsoft YaHei UI", 14))
bars = [cv.create_rectangle(0, 0, 0, 0, fill="#43a047", outline="") for _ in range(3)]
trail = cv.create_line(*[c for t in range(N_TRAIL) for c in (330 + 190 * math.sin(t * 0.012), 560 - t * 0.55)],
                       fill="#4fc3f7", width=2)
cv.create_rectangle(300, 540, 360, 650, fill="#37474f", outline=FG, width=2)
for x, y in ((286, 550), (354, 550), (286, 615), (354, 615)):
    cv.create_rectangle(x, y, x + 14, y + 30, fill="#222222", outline=FG)
series = [cv.create_line(0, 0, 0, 0, fill=c, width=2) for c in ("#66bb6a", "#ffa726", "#ef5350")]
gdot = cv.create_oval(0, 0, 0, 0, fill="#ffca28", outline="")
wheel_text = [cv.create_text(800 + (i % 3) * 160, 652 + (i // 3) * 26, anchor="w", text="", fill=DIM,
                             font=("Microsoft YaHei UI", 10)) for i in range(12)]


def frame(n):
    rpm = (n * 37) % 7200
    for cx, cy, r, f, item, val, v in ((210, 210, 140, rpm / 7200, needle_rpm, value_rpm, rpm),
                                       (590, 210, 140, (rpm * 0.03) % 1.0, needle_spd, value_spd, rpm * 0.03)):
        ang = math.radians(225 + 270 * f)
        cv.coords(item, cx, cy, cx + r * math.cos(ang), cy + r * math.sin(ang))
        cv.itemconfigure(val, text=f"{v:.0f}")
    for k, (item, x) in enumerate(zip(bars, (1000, 1070, 1140))):
        f = max(-1.0, min(1.0, math.sin(n * 0.05 * (k + 1))))
        if f >= 0:
            cv.coords(item, x + 20, 590 - 260 * f, x + 40, 590)
        else:
            cv.coords(item, x + 20 + 20 * f, 330, x + 20, 590)
    pts = []
    for t in range(N_TRAIL):
        tt = t + n
        pts += [330 + 190 * math.sin(tt * 0.012), 560 - (tt % 300) * 0.55]
    cv.coords(trail, *pts)
    for k, item in enumerate(series):
        cv.coords(item, *[c for i in range(0, N_SERIES, 4)
                          for c in (800 + 2.2 * i, 480 + 60 - 60 * (math.sin((i + n * 4) / 14.0 + k) * 0.5 + 0.5))])
    gx, gy = 1070 + 80 * math.cos(n * 0.07), 530 + 80 * math.sin(n * 0.11)
    cv.coords(gdot, gx - 7, gy - 7, gx + 7, gy + 7)
    for i, item in enumerate(wheel_text):
        cv.itemconfigure(item, text=f"FL {i * 10 + n % 100:4d} N  κ {math.sin(i + n * 0.01):+.2f}")


root.update()
ms = []
for n in range(300):
    t0 = time.perf_counter()
    frame(n)
    root.update_idletasks()  # 这里真正重画
    ms.append((time.perf_counter() - t0) * 1000)
ms.sort()
print(f"tkinter {sys.modules['tkinter'].TkVersion}: 每帧 p50={ms[150]:.2f} ms p99={ms[297]:.2f} ms max={ms[-1]:.2f} ms"
      f" → 上限约 {1000 / ms[150]:.0f} fps")
root.destroy()
