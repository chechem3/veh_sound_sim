"""输入适配层：InputSource 协议 + 键盘/滑条兜底 + CSV 回放。

read(dt) 由音频回调逐块调用，只做快照与轻量动力学，不做阻塞操作；
键盘轮询在界面线程里通过 poll_keys() 完成。
"""
import ctypes
import csv
import sys
import time

from .binding import VehSoundInput, SURFACES

if sys.platform == "win32":
    import msvcrt

RPM_IDLE = 900.0
RPM_RISE_SECONDS = 0.25  # 转速一阶滞后时间常数


def _clamp01(value):
    return max(0.0, min(1.0, value))


class InputSource:
    def read(self, dt: float) -> VehSoundInput:
        raise NotImplementedError


class SliderInput(InputSource):
    """键盘兜底输入：W/S 油门、X/Z 滑移、G 循环切路面、R 着火、B 起动机、Q 退出。"""

    KEY_THROTTLE_UP = b"w"
    KEY_THROTTLE_DOWN = b"s"
    KEY_SLIP_UP = b"x"
    KEY_SLIP_DOWN = b"z"
    KEY_SURFACE = b"g"
    KEY_RUNNING = b"r"
    KEY_CRANKING = b"b"
    KEY_QUIT = b"q"

    def __init__(self, rpm_limit=6300.0):
        self.rpm_limit = rpm_limit
        self.throttle = 0.0
        self.slip = 0.0
        self.surface = 0
        self.running = False
        self.cranking = False
        self.quit_requested = False
        self.rpm = 0.0
        self.speed = 0.0
        self._last_poll = time.perf_counter()

    def poll_keys(self):
        """界面线程调用：消费按键缓冲（每个按键事件计一次）。"""
        if sys.platform != "win32":
            return
        while msvcrt.kbhit():
            key = msvcrt.getch().lower()
            if key == self.KEY_THROTTLE_UP:
                self.throttle = _clamp01(self.throttle + 0.05)
            elif key == self.KEY_THROTTLE_DOWN:
                self.throttle = _clamp01(self.throttle - 0.05)
            elif key == self.KEY_SLIP_UP:
                self.slip = _clamp01(self.slip + 0.05)
            elif key == self.KEY_SLIP_DOWN:
                self.slip = _clamp01(self.slip - 0.05)
            elif key == self.KEY_SURFACE:
                self.surface = (self.surface + 1) % len(SURFACES)
            elif key == self.KEY_RUNNING:
                self.running = not self.running
            elif key == self.KEY_CRANKING:
                self.cranking = not self.cranking
            elif key == self.KEY_QUIT:
                self.quit_requested = True

    def read(self, dt: float) -> VehSoundInput:
        dt = min(max(dt, 1e-4), 0.1)
        target = (900.0 + self.throttle * (self.rpm_limit - 900.0)) if self.running else 0.0
        if self.cranking:
            target = max(target, 250.0)
        self.rpm += (target - self.rpm) * min(1.0, dt / (RPM_RISE_SECONDS / 3.0))
        speed_target = self.throttle * 120.0 if self.running else 0.0
        self.speed += (speed_target - self.speed) * min(1.0, dt / 0.6)
        out = VehSoundInput(
            rpm=self.rpm,
            throttle=self.throttle,
            speed=self.speed,
            slip=self.slip,
            slip_angle=0.0,
            surface=self.surface,
            grass=SURFACES[self.surface] in ("dirt", "gravel", "grass"),
            running=self.running and self.rpm > 200.0,
            cranking=self.cranking,
            stall=0.0,
        )
        return out


class ReplayInput(InputSource):
    """CSV 回放输入：列 rpm,throttle,speed,slip,surface（surface 用名字或序号）。

    rows_per_second 是录制时的采样率；播完循环。供 Open-Car-Dynamics 生成的
    状态数据接进来做验证（计划 D4/步骤 8）。
    """

    def __init__(self, path, rows_per_second=50.0):
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            self.rows = list(reader)
        if not self.rows:
            raise ValueError(f"回放文件没有数据行: {path}")
        self.rows_per_second = rows_per_second
        self._pos = 0.0
        self._last = time.perf_counter()

    def read(self, dt: float) -> VehSoundInput:
        self._pos += dt * self.rows_per_second
        if self._pos >= len(self.rows):
            self._pos -= len(self.rows)
        row = self.rows[int(self._pos)]
        surface_name = str(row["surface"]).strip()
        surface = SURFACES.index(surface_name) if surface_name in SURFACES else int(float(row["surface"]))
        return VehSoundInput(
            rpm=float(row["rpm"]),
            throttle=float(row["throttle"]),
            speed=float(row["speed"]),
            slip=float(row["slip"]),
            slip_angle=0.0,
            surface=surface,
            grass=SURFACES[surface] in ("dirt", "gravel", "grass"),
            running=float(row["rpm"]) > 200.0,
            cranking=False,
            stall=0.0,
        )


class ScriptedInput(InputSource):
    """脚本化输入：油门三角波 + 滑移脉冲，供稳定性测试（AC7）使用。"""

    def __init__(self, period=8.0):
        self.period = period
        self._t = 0.0

    def read(self, dt: float) -> VehSoundInput:
        self._t += dt
        phase = (self._t % self.period) / self.period
        throttle = 1.0 - abs(2.0 * phase - 1.0)  # 0→1→0 三角波
        slip = _clamp01((self._t % 4.0) - 0.5)   # 周期性的滑移脉冲
        return VehSoundInput(
            rpm=900.0 + throttle * 5400.0,
            throttle=throttle,
            speed=throttle * 120.0,
            slip=slip,
            slip_angle=0.0,
            surface=0,
            grass=False,
            running=True,
            cranking=False,
            stall=0.0,
        )
