"""输入适配层：InputSource 协议 + 键盘/滑条兜底 + CSV 回放。

read(dt) 由音频回调逐块调用，只做快照与轻量动力学，不做阻塞操作；
键盘轮询在界面线程里通过 poll_keys() 完成。
"""
import ctypes
import csv
import math
import sys
import time

from .binding import VehModelPedals, VehSoundInput, VEH_MODEL_DT, SURFACES

if sys.platform == "win32":
    import msvcrt

RPM_IDLE = 900.0
RPM_RISE_SECONDS = 0.25  # 转速一阶滞后时间常数（SliderInput 占位模型用）


def _clamp01(value):
    return max(0.0, min(1.0, value))


def _safe_dt(value, lo, hi):
    """回调给出的时间间隔钳到 [lo, hi]；非有限数当作 lo，绝不让 NaN 进入状态（进了累加器模型就再也不会步进）。"""
    if not math.isfinite(value):
        return lo
    return min(max(value, lo), hi)


def _key_held(vk):
    """Windows 异步键位查询（按住即生效），非 Windows 一律返回 False。"""
    if sys.platform != "win32":
        return False
    return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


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

    def poll_keys(self, dt=0.0):
        """界面线程调用：消费按键缓冲（每个按键事件计一次）。dt 与 ModelInput 同签名，这里不用。"""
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
        dt = _safe_dt(dt, 1e-4, 0.1)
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


class ModelInput(InputSource):
    """车辆模型输入源（默认）：键盘踏板/转向 → veh_model 1 ms 步进 → VehSoundInput。

    键位：W/S 油门、X/Z 刹车、A/D（或 ←/→）转向、Q/E 升降挡、T 自动/手动、
    G 路面循环、R 着火、B 起动机、Esc 退出。转速与滑移来自模型，不再手动给。
    """

    _VK = {"w": 0x57, "s": 0x53, "x": 0x58, "z": 0x5A, "a": 0x41, "d": 0x44,
           "q": 0x51, "e": 0x45, "t": 0x54, "g": 0x47, "r": 0x52, "b": 0x42,
           "esc": 0x1B, "left": 0x25, "right": 0x27}

    def __init__(self, model_core):
        self.m = model_core
        self._ped = VehModelPedals()
        self.throttle = 0.0
        self.brake = 0.0
        self.steer = 0.0
        self.surface = 0
        self.running = False
        self.cranking = False
        self.auto_gearbox = True
        self.quit_requested = False
        self.rpm = 0.0
        self.speed_kmh = 0.0
        self.slip = 0.0
        self.gear = 0
        self._gear_pending = 0
        self._edge = {}  # 上一次轮询时各键是否按着，用来取"按下的瞬间"
        self._acc = 0.0
        self._last_poll = time.perf_counter()

    # 切换类按键：按下的瞬间触发一次（按住不重复触发，也不阻塞等松手）
    _TOGGLES = (("t", "auto_gearbox"), ("g", "surface"), ("r", "running"), ("b", "cranking"))

    def poll_keys(self, dt: float):
        """界面线程调用：连续键位状态 → 踏板值。

        dt 是距上次调用的真实间隔：油门/刹车/转向按真实时间变化，不随界面循环的快慢改变。
        换挡请求（手动模式下的 Q/E）同样只在按下的瞬间发一次。
        """
        dt = _safe_dt(dt, 1e-4, 0.1)
        held = {name: _key_held(code) for name, code in self._VK.items()}
        if held["w"]:
            self.throttle = _clamp01(self.throttle + 0.55 * dt)
        if held["s"]:
            self.throttle = _clamp01(self.throttle - 0.55 * dt)
        if held["x"]:
            self.brake = _clamp01(self.brake + 0.8 * dt)
        if held["z"]:
            self.brake = _clamp01(self.brake - 0.8 * dt)
        left, right = held["a"] or held["left"], held["d"] or held["right"]
        if left and not right:
            self.steer = max(-1.0, self.steer - 1.4 * dt)
        elif right and not left:
            self.steer = min(1.0, self.steer + 1.4 * dt)
        else:
            # 回正
            self.steer -= self.steer * min(1.0, dt / 0.15)

        pressed = {name: down and not self._edge.get(name, False) for name, down in held.items()}
        self._edge = held
        for name, attr in self._TOGGLES:
            if pressed[name]:
                if attr == "surface":
                    self.surface = (self.surface + 1) % len(SURFACES)
                else:
                    setattr(self, attr, not getattr(self, attr))
        if not self.auto_gearbox:
            if pressed["e"]:
                self._gear_pending = 1
            elif pressed["q"]:
                self._gear_pending = -1
        if held["esc"]:
            self.quit_requested = True

    def read(self, dt: float) -> VehSoundInput:
        """音频回调调用：按 1 ms 固定步长推进模型，返回组装好的 VehSoundInput。"""
        self._acc += _safe_dt(dt, 1e-4, 0.1)
        steps = 0
        while self._acc >= VEH_MODEL_DT and steps < 40:
            self._ped.throttle = self.throttle
            self._ped.brake = self.brake
            self._ped.steer = self.steer
            self._ped.gear_request = self._gear_pending
            self._ped.auto_gearbox = self.auto_gearbox
            self._ped.surface = self.surface
            self._ped.running = self.running
            self._ped.cranking = self.cranking
            self.m.set_pedals(self._ped)
            self.m.step()
            self._gear_pending = 0
            self._acc -= VEH_MODEL_DT
            steps += 1
        out = self.m.read_out()
        self.rpm = out.rpm
        self.speed_kmh = out.speed_kmh
        self.slip = out.slip
        self.gear = out.gear
        # 模型的 speed_kmh 是车身系纵向速度（倒车/甩尾时为负）；声音核心要求车速为非负大小
        return VehSoundInput(
            rpm=out.rpm,
            throttle=self.throttle,
            speed=abs(out.speed_kmh),
            slip=out.slip,
            slip_angle=0.0,
            surface=self.surface,
            grass=SURFACES[self.surface] in ("dirt", "gravel", "grass"),
            running=out.running,
            cranking=self.cranking and self.rpm < RPM_IDLE,
            stall=0.0,
        )
