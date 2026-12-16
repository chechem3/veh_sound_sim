"""离线驱动 veh_model 的小工具，供 host-pc/tools 下的验证脚本共用。

ModelSim：按 1 ms 步进、每步独立快照、可覆盖 config；踏板值原样传给核心，不在宿主侧钳位。
Checker：收集断言并逐条打印，末行汇总。
"""
import ctypes
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.binding import (  # noqa: E402,F401
    VEH_MODEL_DT, VehModelConfig, VehModelCore, VehModelOut, VehModelPedals,
    vehicle_model_default_config,
)

GRAV = 9.81
DLL = ROOT / "build" / "vehicle-model" / "Release" / "veh_model.dll"
SURFACES = ("asphalt", "asphalt_wet", "cobble", "ice", "dirt", "gravel", "grass")


def make_config(**overrides) -> VehModelConfig:
    """缺省 config 加覆盖，字段名与 C 结构体一致。"""
    cfg = vehicle_model_default_config()
    for key, value in overrides.items():
        setattr(cfg, key, value)
    return cfg


class Checker:
    def __init__(self, title):
        self.title = title
        self.fails = []
        self.passed = 0

    def check(self, cond, msg):
        print(("PASS: " if cond else "FAIL: ") + msg)
        if cond:
            self.passed += 1
        else:
            self.fails.append(msg)
        return bool(cond)

    def finish(self):
        if self.fails:
            print(f"{self.title} FAIL（{len(self.fails)} 条未过）")
            return 1
        print(f"{self.title} PASS")
        return 0


class ModelSim:
    """一步 = 1 ms。gear_request 是单步有效的：每步之后由这里清零。"""

    def __init__(self, cfg=None):
        self.core = VehModelCore(DLL)
        self.cfg = cfg if cfg is not None else vehicle_model_default_config()
        rc = self.core.init(self.cfg)
        if rc != 0:
            raise RuntimeError(f"车辆模型初始化失败（rc={rc}）")
        self.ped = VehModelPedals(auto_gearbox=True, running=True)
        self.last = None
        self.dist = 0.0
        self.steps = 0
        self.rc = 0

    @property
    def weight(self):
        return (self.cfg.mass_sprung + 4.0 * self.cfg.mass_unsprung) * GRAV

    @property
    def static_front(self):
        cfg = self.cfg
        return cfg.mass_sprung * GRAV * cfg.b / (cfg.a + cfg.b) + 2.0 * cfg.mass_unsprung * GRAV

    def step(self, throttle=0.0, brake=0.0, steer=0.0, **kw):
        """设置踏板并推进一步。kw 可含 surface / running / cranking / auto_gearbox。"""
        p = self.ped
        p.throttle, p.brake, p.steer = throttle, brake, steer
        for name in ("surface", "running", "cranking", "auto_gearbox"):
            if name in kw:
                setattr(p, name, kw[name])
        p.gear_request = kw.get("gear_request", 0)
        d, ptr = self.core.dll, self.core._ptr
        rc = d.veh_model_set_pedals(ptr, ctypes.byref(p))
        rc |= d.veh_model_step(ptr)
        out = VehModelOut()
        d.veh_model_out(ptr, ctypes.byref(out))
        self.rc = rc
        self.last = out
        self.steps += 1
        self.dist += out.speed_kmh / 3.6 * VEH_MODEL_DT
        return out

    def run(self, seconds, fn):
        """fn(t, 上一步输出或 None) -> (油门, 刹车, 转向) 或 dict（step 的关键字参数）。返回最后一步输出。"""
        out = None
        for i in range(int(round(seconds / VEH_MODEL_DT))):
            args = fn(i * VEH_MODEL_DT, self.last)
            out = self.step(*args) if isinstance(args, tuple) else self.step(**args)
        return out


def violations(sim, out):
    """模型在任何输入下都应满足的不变量；返回违反项描述（空列表 = 全部成立）。"""
    cfg = sim.cfg
    bad = []
    vals = (out.rpm, out.speed_kmh, out.slip, out.lateral_g, out.yaw_rate, *out.wx, *out.fz)
    if not all(math.isfinite(v) for v in vals):
        bad.append("输出含非有限数")
        return bad
    if not 0.0 <= out.rpm <= cfg.rpm_limit * 1.0001:
        bad.append(f"rpm {out.rpm:.0f} 越界")
    if not 0.0 <= out.slip <= 1.0:
        bad.append(f"slip {out.slip:.3f} 越界")
    if not -15.0 * 3.6 <= out.speed_kmh <= 120.0 * 3.6:
        bad.append(f"车速 {out.speed_kmh:.1f} 越界")
    if abs(out.yaw_rate) > 2.0001:
        bad.append(f"横摆角速度 {out.yaw_rate:.3f} 越界")
    if out.lateral_g > max(cfg.mu_scale) * 1.0001:
        bad.append(f"侧向加速度 {out.lateral_g:.3f} g 超过最大 μ")
    if not -1 <= out.gear <= 5:
        bad.append(f"挡位 {out.gear} 越界")
    if max(abs(w) for w in out.wx) > 300.0001:
        bad.append("轮速越界")
    if min(out.fz) < 0.0:
        bad.append("垂向载荷为负")
    if abs(sum(out.fz) - sim.weight) > 0.02 * sim.weight:
        bad.append(f"四轮载荷和 {sum(out.fz):.0f} N ≠ 整车重量 {sim.weight:.0f} N")
    return bad
