"""AC2：车辆模型物理合理性断言，逐条对应计划 AC2。

用法：python host-pc/tools/verify_model_physics.py
"""
import ctypes
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.binding import (  # noqa: E402
    VEH_MODEL_DT, VehModelCore, VehModelOut, VehModelPedals, vehicle_model_default_config,
)

DLL = ROOT / "build" / "vehicle-model" / "Release" / "veh_model.dll"
GRAV = 9.81
FAILS = []


def check(cond, msg):
    print(("PASS: " if cond else "FAIL: ") + msg)
    if not cond:
        FAILS.append(msg)


class Sim:
    """1 ms 步进的模型驱动器。core.read_out 复用同一块缓冲，所以每步让 DLL 写进独立快照。"""

    def __init__(self, surface=0, record=True):
        self.core = VehModelCore(DLL)
        self.cfg = vehicle_model_default_config()
        if self.core.init(self.cfg) != 0:
            raise RuntimeError("车辆模型初始化失败")
        self.record = record
        self.outs = []
        self.last = None
        self.dist = 0.0
        self._ped = VehModelPedals(auto_gearbox=True, running=True, surface=surface)

    @property
    def weight(self):
        return (self.cfg.mass_sprung + 4.0 * self.cfg.mass_unsprung) * GRAV

    @property
    def static_front(self):
        cfg = self.cfg
        return cfg.mass_sprung * GRAV * cfg.b / (cfg.a + cfg.b) + 2.0 * cfg.mass_unsprung * GRAV

    def step(self, throttle, brake=0.0, steer=0.0):
        p = self._ped
        p.throttle, p.brake, p.steer = throttle, brake, steer
        self.core.set_pedals(p)
        self.core.step()
        snap = VehModelOut()
        self.core.dll.veh_model_out(self.core._ptr, ctypes.byref(snap))
        self.dist += snap.speed_kmh / 3.6 * VEH_MODEL_DT
        self.last = snap
        if self.record:
            self.outs.append(snap)
        return snap

    def run(self, seconds, fn):
        """fn(t, 上一步输出或 None) -> (throttle, brake, steer)。"""
        for i in range(int(seconds / VEH_MODEL_DT)):
            self.last = self.step(*fn(i * VEH_MODEL_DT, self.last))
        return self.outs


def road_wx(out, sim):
    """车速对应的滚动轮速 rad/s。"""
    return abs(out.speed_kmh) / 3.6 / sim.cfg.wheel_radius


def first_lock(outs, sim, w0, w1, min_kmh=10.0):
    """一对轮子首次抱死（轮速 < 10% 滚动轮速且车速仍高于 min_kmh）的时刻；没抱死返回 None。"""
    for i, o in enumerate(outs):
        if o.speed_kmh < min_kmh:
            return None
        if max(o.wx[w0], o.wx[w1]) < 0.1 * road_wx(o, sim):
            return i * VEH_MODEL_DT
    return None


def first_slip_above(outs, threshold):
    for i, o in enumerate(outs):
        if o.slip > threshold:
            return i * VEH_MODEL_DT
    return None


def check_invariants(name, sim):
    """任何工况都应成立：四轮载荷之和 = 整车重量、侧向加速度不超过 μ·g、输出全有限。"""
    worst = max(abs(sum(o.fz) - sim.weight) / sim.weight for o in sim.outs)
    check(worst < 0.02, f"{name}：载荷转移守恒，四轮载荷和 = 整车重量（最大偏差 {worst:.2%}）")
    mu = sim.cfg.mu_scale[sim._ped.surface]
    lat = max(o.lateral_g for o in sim.outs)
    check(lat <= mu + 0.1, f"{name}：侧向加速度 {lat:.2f} g 不超过路面 μ（{mu:.2f}）+ 0.1")
    finite = all(
        math.isfinite(v)
        for o in sim.outs
        for v in (o.rpm, o.speed_kmh, o.slip, o.lateral_g, o.yaw_rate, *o.wx, *o.fz)
    )
    check(finite, f"{name}：输出全为有限数")


def main():
    # ---- 1) 全油门起步：载荷后移；驱动超出附着 → 滑移率上升 ----
    s = Sim()
    s.run(2.0, lambda t, o: (1.0, 0.0, 0.0))
    front = [o.fz[0] + o.fz[1] for o in s.outs]
    rear = [o.fz[2] + o.fz[3] for o in s.outs]
    sf, sr = s.static_front, s.weight - s.static_front
    check(min(front) < 0.93 * sf and max(rear) > 1.07 * sr,
          f"全油门起步前轴减载、后轴增载（前 {sf:.0f}→{min(front):.0f} N，"
          f"后 {sr:.0f}→{max(rear):.0f} N）")
    peak = max(o.slip for o in s.outs)
    check(peak > 0.3, f"驱动超出附着 → 滑移率上升（slip 峰值 {peak:.2f}）")
    v = s.last.speed_kmh
    check(v > 15.0, f"全油门 2 秒车速 {v:.1f} km/h > 15")
    check_invariants("全油门起步", s)

    # ---- 2) 0.7 油门 15 s：slip 升起后随抓地收敛；自动升挡；转速锯齿 ----
    s = Sim()
    s.run(15.0, lambda t, o: (0.7, 0.0, 0.0))
    early = max(o.slip for o in s.outs[:3000])
    tail = s.outs[-5000:]
    late = sum(o.slip for o in tail) / len(tail)
    check(early > 0.3 and late < 0.15,
          f"slip 输出先升后随抓地收敛（前 3 s 峰值 {early:.2f}，末 5 s 均值 {late:.3f}）")
    gears = [o.gear for o in s.outs]
    ups = [i for i in range(1, len(gears)) if gears[i] > gears[i - 1]]
    check(len(ups) >= 1, f"自动升挡 {len(ups)} 次（≥1）")
    shift_up = s.cfg.shift_up_rpm
    teeth = [(max(o.rpm for o in s.outs[max(0, i - 500):i]),
              min(o.rpm for o in s.outs[i:i + 600])) for i in ups]
    check(all(b >= 0.9 * shift_up and a <= 0.8 * b for b, a in teeth),
          "升挡前转速贴近升挡点、升挡后回落（rpm 锯齿："
          + "，".join(f"{b:.0f}→{a:.0f}" for b, a in teeth) + f"，升挡点 {shift_up:.0f}）")
    check_invariants("0.7 油门加速", s)

    # ---- 3) 刹车到底：前轮先抱死（κ→−1）、slip→1；抱死制动距离比不抱死短到合理量级 ----
    s = Sim()
    s.run(6.0, lambda t, o: (1.0, 0.0, 0.0))
    n0 = len(s.outs)
    s.run(3.0, lambda t, o: (0.0, 1.0, 0.0))
    braking = s.outs[n0:]
    t_front, t_rear = first_lock(braking, s, 0, 1), first_lock(braking, s, 2, 3)
    fmt = lambda x: "未抱死" if x is None else f"{x:.2f} s"  # noqa: E731
    check(t_front is not None and (t_rear is None or t_front < t_rear),
          f"刹车到底前轮先抱死（前轮 {fmt(t_front)}，后轮 {fmt(t_rear)}）")
    peak = max(o.slip for o in braking)
    check(peak >= 0.9, f"抱死 slip→1（峰值 {peak:.2f}）")
    v0, v1 = braking[0].speed_kmh, s.last.speed_kmh
    check(v1 < 0.5 * v0, f"制动使车速下降过半（{v0:.0f} → {v1:.1f} km/h）")

    def stop_test(brake):
        s2 = Sim(record=False)
        s2.run(5.0, lambda t, o: (0.7, 0.0, 0.0))
        v_start, d0, locked = s2.last.speed_kmh, s2.dist, False
        for _ in range(int(12.0 / VEH_MODEL_DT)):
            o = s2.step(0.0, brake=brake)
            if o.speed_kmh > 10.0 and min(o.wx) < 0.1 * road_wx(o, s2):
                locked = True
            if o.speed_kmh < 1.0:
                break
        return v_start, s2.dist - d0, locked

    stops = {b: stop_test(b) for b in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)}
    v_start, d_locked, _ = stops[1.0]
    free = {b: d for b, (_, d, locked) in stops.items() if not locked}
    best_free_b = min(free, key=free.get)
    ratio = d_locked / free[best_free_b]
    check(0.4 <= ratio <= 0.9,
          f"抱死制动距离比不抱死短到合理量级（{v_start:.0f} km/h 起刹：踩死 {d_locked:.1f} m，"
          f"最强不抱死（刹车 {best_free_b}）{free[best_free_b]:.1f} m，比 {ratio:.2f}）")
    g = (v_start / 3.6) ** 2 / (2 * d_locked) / GRAV
    check(0.6 <= g <= 1.1, f"抱死减速度合理（{g:.2f} g ≈ 滑动摩擦水平）")
    check_invariants("刹车到底", s)

    # ---- 4) 稳态转向：侧偏角出现、横摆角速度方向正确、载荷右移 ----
    # 0.5 油门加速（不烧胎）到 35 km/h 后滑行；全油门烧胎后收油，旋转起来的动力链还会把车
    # 继续推着加速，入弯速度不可控。入弯过程不带油门：1 挡带油转向时内侧后轮会先失去附着，
    # 那是动力过度转向，不是这里要验的稳态转向。
    s = Sim()
    s.run(6.0, lambda t, o: (0.5 if (o is None or o.speed_kmh < 35.0) else 0.0, 0.0, 0.0))
    n1 = len(s.outs)
    s.run(2.0, lambda t, o: (0.0, 0.0, 0.25))
    turn = s.outs[n1:]
    straight = s.outs[n1 - 500:n1]
    base = sum(o.slip for o in straight) / len(straight)
    steady = turn[len(turn) // 2:]
    slip_turn = max(o.slip for o in turn)
    slip_steady = max(o.slip for o in steady)
    lat_steady = sum(o.lateral_g for o in steady) / len(steady)
    v_entry = turn[0].speed_kmh
    check(slip_turn > base + 0.03 and slip_steady > base + 0.01,
          f"稳态转向出现侧偏角（{v_entry:.0f} km/h 入弯，轮胎滑移利用率 直线 {base:.3f} → "
          f"入弯瞬时 {slip_turn:.2f}、稳态 {slip_steady:.2f}）")
    check(0.2 < lat_steady < 0.8, f"稳态侧向加速度 {lat_steady:.2f} g，在线性区间内（未到附着极限）")
    yaw_min = min(o.yaw_rate for o in turn[len(turn) // 2:])
    lat = max(o.lateral_g for o in turn)
    check(yaw_min > 0.0 and lat > 0.05,
          f"左转横摆角速度为正且产生侧向加速度（后半段最小横摆 {yaw_min:.3f} rad/s，"
          f"侧向 {lat:.2f} g）")
    mid = turn[len(turn) // 2]
    yaw_kin = mid.speed_kmh / 3.6 * (0.25 * s.cfg.max_steer_deg * math.pi / 180.0) / (s.cfg.a + s.cfg.b)
    check(0.6 * yaw_kin <= yaw_min <= 1.4 * yaw_kin,
          f"稳态横摆角速度接近运动学值 v·δ/L（实测 ≥{yaw_min:.3f}，运动学 {yaw_kin:.3f} rad/s）")
    mid = turn[len(turn) // 2]
    check(mid.fz[1] + mid.fz[3] > mid.fz[0] + mid.fz[2],
          f"左转载荷右移（左 {mid.fz[0] + mid.fz[2]:.0f} N，右 {mid.fz[1] + mid.fz[3]:.0f} N）")
    check_invariants("稳态转向", s)

    # ---- 5) 冰面（μ 0.3）比沥青先打滑 ----
    s_ice = Sim(surface=3)
    s_ice.run(1.5, lambda t, o: (0.3, 0.0, 0.0))
    s_asp = Sim(surface=0)
    s_asp.run(1.5, lambda t, o: (0.3, 0.0, 0.0))
    t_ice, t_asp = first_slip_above(s_ice.outs, 0.3), first_slip_above(s_asp.outs, 0.3)
    when = lambda x: "未出现" if x is None else f"{x:.2f} s"  # noqa: E731
    check(t_ice is not None and (t_asp is None or t_ice < t_asp),
          f"冰面比沥青先打滑（同样 0.3 油门：冰面 {when(t_ice)} 出现 slip>0.3，沥青 {when(t_asp)}）")
    check_invariants("冰面起步", s_ice)
    check_invariants("沥青起步", s_asp)

    if FAILS:
        print(f"AC2 FAIL（{len(FAILS)} 条未过）")
        return 1
    print("AC2 PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
