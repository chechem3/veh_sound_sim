"""稳健性：config 校验矩阵、随机踏板长跑、整车参数扫描、原地不漂移、重新 init 完全复位。

用法：python host-pc/tools/verify_model_robustness.py [随机种子数，默认 120]
"""
import ctypes
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sim_harness import (  # noqa: E402
    DLL, VEH_MODEL_DT, Checker, ModelSim, VehModelCore, VehModelOut, VehModelPedals,
    make_config, vehicle_model_default_config, violations,
)

INF = float("inf")
NAN = float("nan")
# 必须为有限正数的字段（与 C 侧 ConfigValid 的约定一致）
POSITIVE = ("mass_sprung", "a", "b", "track_width", "cg_height", "wheel_radius", "Iz", "Iw",
            "Ixx_roll", "Iyy_pitch", "reverse_ratio", "final_drive", "Ie", "clutch_capacity",
            "max_torque", "idle_rpm", "shift_down_rpm", "shift_up_rpm", "rpm_limit",
            "pacejka_b", "pacejka_c", "max_steer_deg", "steer_rate", "cd_a")


def config_matrix(c):
    """每个字段 × 各类非法值都必须被拒绝，且被拒绝后状态不可推进；边界上的合法值必须能用。"""
    core = VehModelCore(DLL)
    raw = (ctypes.c_char * core.dll.veh_model_state_bytes())()
    ptr = ctypes.cast(raw, ctypes.c_void_p)
    d = core.dll

    def attempt(cfg):
        """在从未初始化的缓冲上 init，再踩全油门推进一步。返回 (init 返回码, step 返回码, 输出)。"""
        ctypes.memset(raw, 0, ctypes.sizeof(raw))
        rc_init = d.veh_model_init(ptr, ctypes.byref(cfg))
        ped = VehModelPedals(throttle=1.0, running=True)
        d.veh_model_set_pedals(ptr, ctypes.byref(ped))
        rc_step = d.veh_model_step(ptr)
        out = VehModelOut()
        d.veh_model_out(ptr, ctypes.byref(out))
        return rc_init, rc_step, out

    def with_field(field, index, value):
        cfg = vehicle_model_default_config()
        if index is None:
            setattr(cfg, field, value)
        else:
            getattr(cfg, field)[index] = value
        return cfg

    def reject(field, index, values):
        leaked = []
        for v in values:
            rc_init, rc_step, out = attempt(with_field(field, index, v))
            if rc_init >= 0:
                leaked.append(f"{v!r} 被接受")
            elif rc_step >= 0:
                leaked.append(f"{v!r} 之后仍能 step")
            elif not all(math.isfinite(x) for x in (out.rpm, out.speed_kmh, out.slip, *out.fz)):
                leaked.append(f"{v!r} 之后输出非有限数")
        where = field if index is None else f"{field}[{index}]"
        return c.check(not leaked, f"拒绝非法 {where}：{values} -> {'；'.join(leaked) or '全部拒绝且状态不可推进'}")

    def accept(field, index, values):
        bad = []
        for v in values:
            rc_init, rc_step, out = attempt(with_field(field, index, v))
            if rc_init != 0 or rc_step != 0 or not math.isfinite(out.rpm):
                bad.append(f"{v!r}（init={rc_init}, step={rc_step}）")
        where = field if index is None else f"{field}[{index}]"
        return c.check(not bad, f"接受合法 {where}：{values} -> {'；'.join(bad) or '全部可用'}")

    # 标量字段
    for f in POSITIVE:
        reject(f, None, (0.0, -1.0, NAN, INF))
    reject("pacejka_e", None, (NAN, INF, -INF, -0.01, 1.01))
    accept("pacejka_e", None, (0.0, 1.0))
    reject("mass_unsprung", None, (-1.0, NAN, INF))
    accept("mass_unsprung", None, (0.0,))
    reject("brake_torque_front", None, (-1.0, NAN))
    reject("brake_torque_rear", None, (-1.0, NAN))
    accept("brake_torque_front", None, (0.0,))
    reject("rolling_res", None, (-0.01, 0.21, NAN))
    accept("rolling_res", None, (0.0, 0.2))
    reject("road_grade", None, (0.61, -0.61, NAN))
    accept("road_grade", None, (0.6, -0.6))
    reject("peak_slip_ratio", None, (0.0, 1.01, NAN))
    accept("peak_slip_ratio", None, (0.5, 1.0))
    reject("peak_slip_angle_rad", None, (0.0, 0.61, NAN))
    accept("peak_slip_angle_rad", None, (0.6,))
    reject("driven_axle", None, (-1, 2, 99))
    accept("driven_axle", None, (0, 1))
    reject("format_version", None, (0, 2, 99))
    accept("format_version", None, (1,))
    # 数组字段逐元素
    for g in range(5):
        reject("gear_ratios", g, (0.0, -1.0, NAN))
    for s in range(7):
        reject("mu_scale", s, (0.0, -0.1, NAN, 2.01))
    accept("mu_scale", 0, (2.0,))
    for w in range(4):
        reject("k_spring", w, (0.0, -1.0, NAN))
        reject("c_damper", w, (-1.0, NAN))
    accept("c_damper", 0, (0.0,))
    # 字段间关系
    base = vehicle_model_default_config()

    def relation(label, ok, **over):
        cfg = make_config(**over)
        rc_init, rc_step, _ = attempt(cfg)
        good = (rc_init == 0 and rc_step == 0) if ok else (rc_init < 0 and rc_step < 0)
        c.check(good, f"{'接受' if ok else '拒绝'}：{label}（init={rc_init}）")

    relation("降挡点 = 升挡点", False, shift_down_rpm=base.shift_up_rpm)
    relation("怠速 = 降挡点", False, shift_down_rpm=base.idle_rpm)
    relation("怠速 > 降挡点", False, idle_rpm=2500.0)
    relation("红线 < 升挡点", False, rpm_limit=5000.0)
    relation("红线 = 升挡点", True, rpm_limit=base.shift_up_rpm)
    relation("前驱", True, driven_axle=0)
    # 空指针
    cfg = vehicle_model_default_config()
    ped = VehModelPedals(throttle=1.0, running=True)
    out = VehModelOut()
    ctypes.memset(raw, 0, ctypes.sizeof(raw))
    assert d.veh_model_init(ptr, ctypes.byref(cfg)) == 0
    nulls = {
        "init(NULL, cfg)": d.veh_model_init(None, ctypes.byref(cfg)),
        "init(state, NULL)": d.veh_model_init(ptr, None),
        "set_pedals(NULL, ped)": d.veh_model_set_pedals(None, ctypes.byref(ped)),
        "set_pedals(state, NULL)": d.veh_model_set_pedals(ptr, None),
        "step(NULL)": d.veh_model_step(None),
    }
    d.veh_model_out(None, ctypes.byref(out))
    d.veh_model_out(ptr, None)
    c.check(all(rc < 0 for rc in nulls.values()), f"空指针入参全部返回 <0：{nulls}")
    c.check(d.veh_model_last_fault(None) == 1, "last_fault(NULL) 返回 1")


BAD_F = (NAN, INF, -INF, -5.0, 7.0)


def random_pedals(rng, duration_s):
    """按时间排好的踏板事件表 [(t, 状态字典), ...]；最后一条持续到结束。"""
    events = []
    t = 0.0
    st = dict(throttle=0.0, brake=0.0, steer=0.0, surface=0, running=True, cranking=False,
              auto_gearbox=True, gear_request=0, bad=False)
    while t < duration_s:
        if rng.random() < 0.75:
            st["throttle"] = rng.choice((rng.random(), rng.random(), 0.0, 1.0, 0.5))
        if rng.random() < 0.4:
            st["brake"] = rng.choice((rng.random(), 0.0, 1.0))
        if rng.random() < 0.5:
            st["steer"] = rng.choice((rng.uniform(-1.0, 1.0), 0.0, rng.uniform(-0.3, 0.3)))
        if rng.random() < 0.2:
            st["surface"] = rng.randrange(7)
        if rng.random() < 0.04:
            st["running"] = not st["running"]
        if rng.random() < 0.06:
            st["auto_gearbox"] = not st["auto_gearbox"]
        st["gear_request"] = rng.choice((-1, 1)) if rng.random() < 0.1 else 0
        if rng.random() < 0.03:
            st["cranking"] = not st["cranking"]
        st["bad"] = rng.random() < 0.03  # 这一段送非法值，核心须自行钳位
        events.append((t, dict(st)))
        t += rng.uniform(0.02, 0.5)
    return events


def run_seed(seed, duration_s, cfg=None, record=False):
    """跑一个随机种子；返回 (失败描述或 None, 统计, 轨迹或 None)。"""
    rng = random.Random(seed)
    events = random_pedals(rng, duration_s)
    sim = ModelSim(cfg)
    idx, first = 0, True
    bad_steps = 0
    trace = [] if record else None
    for i in range(int(duration_s / VEH_MODEL_DT)):
        t = i * VEH_MODEL_DT
        if idx + 1 < len(events) and t >= events[idx + 1][0]:
            idx, first = idx + 1, True
        st = events[idx][1]
        if st["bad"]:
            bad_steps += 1
            kw = dict(throttle=rng.choice(BAD_F), brake=rng.choice(BAD_F), steer=rng.choice(BAD_F),
                      surface=rng.choice((-5, 99)), gear_request=rng.choice((99, -99, 0)))
        else:
            kw = dict(throttle=st["throttle"], brake=st["brake"], steer=st["steer"],
                      surface=st["surface"], running=st["running"], cranking=st["cranking"],
                      auto_gearbox=st["auto_gearbox"], gear_request=st["gear_request"] if first else 0)
        first = False
        out = sim.step(**kw)
        bad = violations(sim, out)
        if bad:
            return f"种子 {seed} 在 t={t:.3f}s 违反：" + "，".join(bad), None, None
        if record:
            trace.append((out.rpm, out.speed_kmh, out.slip, out.lateral_g, out.yaw_rate, out.gear, *out.fz))
    fault = sim.core.last_fault()
    if fault != 0:
        return f"种子 {seed} 结束时故障位 = {fault}", None, None
    stats = dict(bad_steps=bad_steps)
    return None, stats, trace


def fuzz(c, seeds, duration_s):
    fails, bad_steps, shown = [], 0, 0
    for seed in range(seeds):
        fail, stats, _ = run_seed(seed, duration_s)
        bad_steps += stats["bad_steps"]
        if fail:
            fails.append(fail)
            if shown < 8:
                print("  " + fail)
                shown += 1
    total = seeds * int(duration_s / VEH_MODEL_DT)
    c.check(not fails,
            f"随机踏板 {seeds} 个种子 × {duration_s:.0f} s（共 {total} 步，其中 {bad_steps} 步送了非法值）："
            f"输出有限、各量在界内、四轮载荷守恒、故障位为 0 -> {len(fails)} 个种子违反")
    same = True
    for seed in range(5):
        _, _, a = run_seed(seed, duration_s, record=True)
        _, _, b = run_seed(seed, duration_s, record=True)
        same &= a == b
    c.check(same, f"随机脚本复跑 5 个种子，输出逐位相同")


# (时长 s, 踏板关键字参数, 类型)：类型 False = 普通段，None = 左右猛打段，True = 直线巡航段（查数值抖动）
SEGMENTS = (
    (6.0, dict(throttle=1.0), False),
    (1.5, dict(brake=1.0), False),
    (2.0, {}, False),
    (5.0, dict(throttle=0.8), False),
    (3.0, None, None),
    (3.0, dict(throttle=0.6), True),
    (2.0, dict(brake=0.6, steer=0.2), False),
)


def aggressive(sim, surface=0):
    """一段激烈驾驶，逐步查不变量。返回巡航段的数值抖动比例（float），或第一条被违反的不变量（str）。"""
    chatter = 0.0
    for seconds, kw, kind in SEGMENTS:
        d2_sign, flips, hist = 0, 0, []
        for i in range(int(seconds / VEH_MODEL_DT)):
            if kind is None:
                cur = dict(throttle=0.5, steer=0.3 if i * VEH_MODEL_DT < 1.5 else -0.3)
            else:
                cur = dict(kw)
            out = sim.step(surface=surface, **cur)
            bad = violations(sim, out)
            if bad:
                return "，".join(bad)
            if kind is True:
                hist.append(out.fz[0])
                if len(hist) >= 3:
                    d2 = hist[-1] - 2.0 * hist[-2] + hist[-3]
                    if abs(d2) > 1.0:  # 小于 1 N 的二阶差分当作数值噪声
                        sign = 1 if d2 > 0 else -1
                        if d2_sign and sign != d2_sign:
                            flips += 1
                        d2_sign = sign
        if kind is True:
            chatter = flips / max(1, i + 1 - 2)
    return chatter


VARIANTS = (
    ("缺省（320 N·m 后驱）", {}),
    ("重 SUV：2200 kg、质心 0.72 m、420 N·m", dict(mass_sprung=2200.0, a=1.45, b=1.45, cg_height=0.72,
                                                track_width=1.62, Iz=3300.0, max_torque=420.0)),
    ("跑车：1000 kg、质心 0.42 m、520 N·m", dict(mass_sprung=1000.0, cg_height=0.42, Iz=1400.0, max_torque=520.0)),
    ("很硬的轮胎：峰值滑移率 0.03、峰值侧偏角 0.05 rad",
     dict(peak_slip_ratio=0.03, peak_slip_angle_rad=0.05)),
    ("很软的轮胎：峰值滑移率 0.3、峰值侧偏角 0.3 rad",
     dict(peak_slip_ratio=0.3, peak_slip_angle_rad=0.3)),
    ("小车轮惯量 Iw=0.3", dict(Iw=0.3)),
    ("大车轮惯量 Iw=4.0", dict(Iw=4.0)),
    ("小发动机惯量 Ie=0.05", dict(Ie=0.05)),
    ("大发动机惯量 Ie=0.8", dict(Ie=0.8)),
    ("长齿比 + 红线 9000", dict(gear_ratios=(ctypes.c_float * 5)(5.5, 3.4, 2.4, 1.7, 1.3),
                            shift_up_rpm=8000.0, rpm_limit=9000.0)),
    ("前驱", dict(driven_axle=0)),
    ("全低附着（沥青 0.5、冰 0.15）", dict(mu_scale=(ctypes.c_float * 7)(0.5, 0.4, 0.4, 0.15, 0.3, 0.25, 0.2))),
    ("短轴距 1.6 m", dict(a=0.8, b=0.8)),
    ("大扭矩 900 N·m", dict(max_torque=900.0)),
    ("小横摆惯量 Iz=600", dict(Iz=600.0)),
)


def sweep(c):
    """换整车与轮胎参数重复激烈驾驶：积分器在整个参数空间里都应稳定、不振荡。"""
    for label, over in VARIANTS:
        ok, detail = True, []
        for surface, name in ((0, "沥青"), (3, "冰面")):
            result = aggressive(ModelSim(make_config(**over)), surface)
            if isinstance(result, float):
                detail.append(f"{name}抖动 {result:.1%}")
                ok &= result < 0.2
            else:
                detail.append(f"{name}违反：{result}")
                ok = False
        c.check(ok, f"参数扫描「{label}」-> {'；'.join(detail)}（抖动 = 巡航段垂向载荷二阶差分翻号比例，须 <20%）")


def snap(out):
    return (out.rpm, out.speed_kmh, out.slip, out.lateral_g, out.yaw_rate, out.gear, *out.wx, *out.fz)


def idle_and_reinit(c):
    sim = ModelSim()
    for _ in range(2000):  # 怠速稳定下来
        settled = sim.step()
    for _ in range(int(600.0 / VEH_MODEL_DT)):
        last = sim.step()
    c.check(snap(settled) == snap(last) and last.rpm > 850.0,
            f"原地怠速 600 s 状态逐位不漂移（rpm {last.rpm:.1f}，车速 {last.speed_kmh:.3f} km/h）")

    def full_throttle_trace(sim):
        return [snap(sim.step(1.0)) for _ in range(3000)]

    a = ModelSim()
    aggressive(a)
    assert a.core.init(vehicle_model_default_config()) == 0
    b = ModelSim()
    c.check(full_throttle_trace(a) == full_throttle_trace(b), "激烈驾驶后重新 init，输出与新实例逐位相同")


def main(argv):
    seeds = int(argv[0]) if argv else 120
    c = Checker("稳健性")
    config_matrix(c)
    fuzz(c, seeds, 15.0)
    sweep(c)
    idle_and_reinit(c)
    return c.finish()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
