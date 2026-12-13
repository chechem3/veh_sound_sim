"""终端界面：轮询键盘、刷新状态行。状态读数只读 core/input 的公开字段。"""
import sys
import time

from .binding import SURFACES

HELP = "W/S 油门  X/Z 滑移  G 切路面  R 着火  B 起动机  Q 退出"


def run_loop(audio, input_source, core, fps=20.0):
    if sys.platform == "win32":
        from .input import SliderInput

        print(HELP)
    last_print = 0.0
    while True:
        if sys.platform == "win32":
            input_source.poll_keys()
        if getattr(input_source, "quit_requested", False):
            break
        now = time.perf_counter()
        if now - last_print >= 1.0 / fps:
            last_print = now
            surface = SURFACES[min(getattr(input_source, "surface", 0), len(SURFACES) - 1)]
            print(
                f"\r转速 {getattr(input_source, 'rpm', 0):6.0f} | "
                f"油门 {getattr(input_source, 'throttle', 0):.2f} | "
                f"滑移 {getattr(input_source, 'slip', 0):.2f} | "
                f"路面 {surface:<10} | 故障 {core.last_fault()} | "
                f"underrun {audio.underruns}   ",
                end="",
                flush=True,
            )
        time.sleep(0.01)
    print()
