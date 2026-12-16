"""终端界面：轮询键盘、刷新状态行。状态读数只读 core/input 的公开字段。"""
import sys
import time

from .binding import SURFACES

HELP = "W/S 油门  X/Z 滑移  G 切路面  R 着火  B 起动机  Q 退出"


def run_loop(audio, input_source, core, fps=20.0, help_text=""):
    last_print = 0.0
    last_poll = time.perf_counter()
    while True:
        now = time.perf_counter()
        if sys.platform == "win32" and hasattr(input_source, "poll_keys"):
            # 传真实间隔：循环每 ~10 ms 转一圈，若固定传 1/fps 会让油门/转向的变化速度快好几倍
            input_source.poll_keys(now - last_poll)
        last_poll = now
        if getattr(input_source, "quit_requested", False):
            break
        if now - last_print >= 1.0 / fps:
            last_print = now
            surface = SURFACES[min(getattr(input_source, "surface", 0), len(SURFACES) - 1)]
            gear = getattr(input_source, "gear", 0)
            gear_label = "R" if gear == -1 else str(gear)
            if hasattr(input_source, "auto_gearbox"):
                gear_label += "自动" if input_source.auto_gearbox else "手动"
            print(
                f"\r转速 {getattr(input_source, 'rpm', 0):6.0f} | "
                f"车速 {getattr(input_source, 'speed_kmh', 0):5.1f} km/h | "
                f"挡位 {gear_label:<4} | "
                f"油门 {getattr(input_source, 'throttle', 0):.2f} | "
                f"刹车 {getattr(input_source, 'brake', 0.0):.2f} | "
                f"转向 {getattr(input_source, 'steer', 0.0):+.2f} | "
                f"滑移 {getattr(input_source, 'slip', 0):.2f} | "
                f"路面 {surface:<10} | 故障 {core.last_fault()} | "
                f"underrun {audio.underruns}   ",
                end="",
                flush=True,
            )
        time.sleep(0.01)
    print()
