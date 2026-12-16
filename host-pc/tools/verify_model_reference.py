"""对照检查：模型结果与教科书公式 / 解析解是否一致，整车性能量级是否合理。

期望值不取自模型本身，而来自独立的理论：
- 载荷转移 ΔFz = m·a·h/L（纵向）、m·ay·h/track（横向）
- 空挡滑行与坡道是同一个常微分方程的解：m_eff·dv/dt = −cd_a·v|v| − f_r·W·tanh(v/0.3) − W·坡度，
  其中等效质量 m_eff = 整车质量 + 四个车轮旋转惯量的折算（4·Iw/r²）
- 附着极限侧向加速度 = μ·g；空挡抱死减速度 = 滑动摩擦水平 × μ·g + 空气阻力与滚阻的贡献
  （滑动水平按魔术公式在深滑处的取值算）
- 极速 = sqrt((最高挡驱动力 − 滚动阻力) / cd_a)；挂挡咬合时 转速 = 轮速 × 变速比 × 主减速比

用法：python host-pc/tools/verify_model_reference.py
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sim_harness import GRAV, SURFACES, VEH_MODEL_DT as DT, Checker, ModelSim, make_config  # noqa: E402


def magic(s, b, c_, e):
    bs = b * s
    return math.sin(c_ * math.atan(bs - e * (bs - math.atan(bs))))


def slope(v, cfg, weight, m_eff, grade):
    """车身纵向加速度（没有轮胎力、没有驱动力时）：空气阻力 + 滚动阻力 + 坡度。"""
    force = cfg.cd_a * v * abs(v) + cfg.rolling_res * weight * math.tanh(v / 0.3) + weight * grade
    return -force / m_eff


def rk4(v, h, cfg, weight, m_eff, grade):
    k1 = slope(v, cfg, weight, m_eff, grade)
    k2 = slope(v + h / 2 * k1, cfg, weight, m_eff, grade)
    k3 = slope(v + h / 2 * k2, cfg, weight, m_eff, grade)
    k4 = slope(v + h * k3, cfg, weight, m_eff, grade)
    return v + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def drive_until(sim, cond, max_s=60.0, **kw):
    for _ in range(int(max_s / DT)):
        out = sim.step(**kw)
        if cond(out):
            return out
    raise RuntimeError(f"{max_s:.0f} s 内未达到条件（车速 {sim.last.speed_kmh:.1f} km/h）")


def to_neutral(sim):
    sim.step(0.0, auto_gearbox=False)
    while sim.last.gear != 0:
        sim.step(0.0, gear_request=-1)


def mass(sim):
    return sim.cfg.mass_sprung + 4.0 * sim.cfg.mass_unsprung


def approach(sim, speed_kmh=55.0):
    drive_until(sim, lambda o: o.speed_kmh >= speed_kmh, throttle=0.7)


def stop_distance(sim, brake=1.0, **kw):
    """从当前车速踩刹车到停：返回 (起刹车速 m/s, 制动距离 m)。kw 透传给 step（如 surface）。"""
    v0, d0 = sim.last.speed_kmh / 3.6, sim.dist
    for _ in range(int(20.0 / DT)):
        if sim.step(0.0, brake, **kw).speed_kmh < 1.0:
            break
    return v0, sim.dist - d0


def coast_and_grade(c):
    # 空挡滑行 vs 解析解（RK4 以 1 ms 积分同一个方程，误差可忽略）
    sim = ModelSim()
    sim.step(0.0, auto_gearbox=False, gear_request=1)
    drive_until(sim, lambda o: o.speed_kmh >= 60.0, throttle=0.6)
    to_neutral(sim)
    m, cfg = mass(sim), sim.cfg
    wheel_eq = 4.0 * cfg.Iw / cfg.wheel_radius ** 2  # 四个车轮旋转惯量折算到平动
    m_eff = m + wheel_eq
    v_ref = v_start = sim.last.speed_kmh / 3.6
    got, t = [], 0.0
    for i in range(int(20.0 / DT)):
        out = sim.step(0.0)
        v_ref = rk4(v_ref, DT, cfg, sim.weight, m_eff, 0.0)
        t = (i + 1) * DT
        if any(abs(t - mk) < DT / 2 for mk in (2.0, 5.0, 10.0, 20.0)):
            got.append((t, out.speed_kmh, v_ref * 3.6))
    err = max(abs(a - b) for _, a, b in got)
    c.check(err < 0.3, f"空挡滑行 20 s 与解析解一致（{v_start * 3.6:.1f} km/h 起滑，等效质量含车轮惯量 {wheel_eq:.0f} kg："
          + "，".join(f"{t:.0f} s 时 {a:.2f} vs {b:.2f}" for t, a, b in got) + f"，最大偏差 {err:.3f} km/h）")
    v2 = next(a for t, a, _ in got if abs(t - 2.0) < 1e-6)
    a_neutral = (v_start * 3.6 - v2) / 3.6 / 2.0  # 头 2 s 的平均减速度

    # 带挡松油门：发动机制动让减速度明显大于空挡（挡位越低越明显）
    sim = ModelSim()
    approach(sim)
    gear, v0 = sim.last.gear, sim.last.speed_kmh
    sim.run(2.0, lambda t, o: (0.0, 0.0, 0.0))
    extra = ((v0 - sim.last.speed_kmh) / 3.6 / 2.0 - a_neutral) / GRAV
    c.check(0.03 <= extra <= 0.16, f"{gear} 挡松油门带挡滑行，比空挡多出 {extra:.3f} g 减速度（发动机制动，应在 0.03~0.16 g）")

    # 坡道：空挡、无制动，从静止放开
    for grade in (0.08, -0.08):
        sim = ModelSim(make_config(road_grade=grade))
        v_ref, got, t = 0.0, [], 0.0
        for i in range(int(6.0 / DT)):
            out = sim.step(0.0, auto_gearbox=False)
            v_ref = rk4(v_ref, DT, sim.cfg, sim.weight, mass(sim) + wheel_eq, grade)
            t = (i + 1) * DT
            if any(abs(t - mk) < DT / 2 for mk in (2.0, 4.0, 6.0)):
                got.append((t, out.speed_kmh, v_ref * 3.6))
        err = max(abs(a - b) for _, a, b in got)
        direction = "上坡向后溜" if grade > 0 else "下坡向前溜"
        c.check(err < 0.1 and abs(got[-1][1]) > 10.0, f"{abs(grade):.0%} 坡道{direction}与解析解一致（"
              + "，".join(f"{t:.0f} s 时 {a:.2f} vs {b:.2f}" for t, a, b in got) + f"，最大偏差 {err:.3f}）")

    # 坡道上踩死刹车能停住；8% 坡上能起步
    sim = ModelSim(make_config(road_grade=0.08))
    out = None
    for _ in range(int(5.0 / DT)):
        out = sim.step(0.0, brake=1.0, auto_gearbox=False)
    c.check(abs(out.speed_kmh) < 0.5, f"8% 坡道踩死刹车 5 s 停得住（车速 {out.speed_kmh:+.3f} km/h）")
    sim = ModelSim(make_config(road_grade=0.08))
    out = sim.run(3.0, lambda t, o: (1.0, 0.0, 0.0))
    c.check(out.speed_kmh > 15.0, f"8% 坡道全油门 3 s 能起步（{out.speed_kmh:.1f} km/h）")


def load_transfer(c):
    # 纵向：0.5 油门 1 挡稳态加速段（不烧胎），前轴减载量应 = m·a·h/L，a 取该窗口的实测加速度
    sim = ModelSim()
    rows = []
    while sim.last is None or sim.last.speed_kmh < 40.0:
        out = sim.step(0.5)
        if 25.0 <= out.speed_kmh <= 40.0:
            rows.append((sim.steps * DT, out.speed_kmh / 3.6, out.fz[0] + out.fz[1]))
    a = (rows[-1][1] - rows[0][1]) / (rows[-1][0] - rows[0][0])
    d_front = sim.static_front - sum(r[2] for r in rows) / len(rows)
    cfg = sim.cfg
    theory = mass(sim) * a * cfg.cg_height / (cfg.a + cfg.b)
    ratio = d_front / theory
    c.check(0.95 <= ratio <= 1.05,
            f"纵向载荷转移 = m·a·h/L（a={a:.2f} m/s²：前轴减载 {d_front:.0f} N，理论 {theory:.0f} N，比 {ratio:.2f}）")

    # 横向：35 km/h 滑行稳态左转，左右之差的一半应 = m·ay·h/track；ay 用 r·v 独立算
    sim = ModelSim()
    sim.run(6.0, lambda t, o: (0.5 if (o is None or o.speed_kmh < 35.0) else 0.0, 0.0, 0.0))
    steady = [sim.step(0.0, 0.0, 0.25) for _ in range(int(2.0 / DT))][1000:]
    n = len(steady)
    ay = sum(o.yaw_rate * o.speed_kmh / 3.6 for o in steady) / n
    d_side = sum((o.fz[1] + o.fz[3]) - (o.fz[0] + o.fz[2]) for o in steady) / n / 2
    theory = mass(sim) * ay * sim.cfg.cg_height / sim.cfg.track_width
    ratio = d_side / theory
    lat_out = sum(o.lateral_g for o in steady) / n
    c.check(0.95 <= ratio <= 1.05, f"横向载荷转移 = m·ay·h/track（ay={ay / GRAV:.2f} g：外侧增载 {d_side:.0f} N，"
          f"理论 {theory:.0f} N，比 {ratio:.2f}）")
    c.check(abs(lat_out - ay / GRAV) < 0.05 * ay / GRAV,
            f"输出的侧向加速度 = r·v/g（输出 {lat_out:.3f} g，由横摆角速度与车速算 {ay / GRAV:.3f} g）")


def surface_limits(c):
    """每种路面：侧向加速度上限 ≈ μ·g；空挡抱死减速度 ≈ 滑动水平 × μ·g + 空气阻力与滚阻。
    带挡抱死（沥青）不应比空挡差 10% 以上——旋转件惯量会分走后轮制动力矩，发动机制动把它补回来。"""
    cfg = make_config()
    slide = magic(9.0, cfg.pacejka_b, cfg.pacejka_c, cfg.pacejka_e)
    g_neutral_asphalt = None
    for idx, name in enumerate(SURFACES):
        mu = cfg.mu_scale[idx]
        sim = ModelSim()
        approach(sim)
        peak = 0.0
        for _ in range(int(1.0 / DT)):
            peak = max(peak, sim.step(0.0, 0.0, 0.35, surface=idx).lateral_g)

        sim = ModelSim()
        approach(sim)
        to_neutral(sim)
        v0, dist = stop_distance(sim, surface=idx)
        g_lock = v0 ** 2 / (2 * dist) / GRAV
        g_expect = slide * mu + (cfg.cd_a * v0 ** 2 / 3 + cfg.rolling_res * sim.weight) / sim.weight
        if idx == 0:
            g_neutral_asphalt = g_lock
        c.check(0.80 * mu <= peak <= 1.03 * mu and 0.92 <= g_lock / g_expect <= 1.06,
                f"{name}（μ={mu:.2f}）：附着极限侧向 {peak:.2f} g（应≈{mu:.2f}），"
                f"空挡抱死减速度 {g_lock:.2f} g（应≈{g_expect:.2f} = 滑动水平 {slide:.3f}×μ + 空气与滚阻）")
    sim = ModelSim()
    approach(sim)
    gear = sim.last.gear
    v0, dist = stop_distance(sim)
    g_in_gear = v0 ** 2 / (2 * dist) / GRAV
    c.check(g_in_gear >= 0.9 * g_neutral_asphalt,
            f"55 km/h {gear} 挡带挡踩死 {g_in_gear:.2f} g，不比空挡（{g_neutral_asphalt:.2f} g）差 10% 以上")


def performance(c):
    sim = ModelSim()
    cfg = sim.cfg
    t100, top, hist = None, None, []
    for i in range(int(150.0 / DT)):
        out = sim.step(1.0)
        hist.append(out.speed_kmh)
        if t100 is None and out.speed_kmh >= 100.0:
            t100 = (i + 1) * DT
        if len(hist) > 2000 and hist[-1] - hist[-2000] < 0.05:  # 2 s 内车速不再变化 = 到极速
            top = out
            break
    drive5 = cfg.max_torque * cfg.gear_ratios[4] * cfg.final_drive / cfg.wheel_radius
    v_top = math.sqrt((drive5 - cfg.rolling_res * sim.weight) / cfg.cd_a) * 3.6
    c.check(t100 is not None and 5.0 <= t100 <= 10.0,
            f"全油门 0→100 km/h 用时 {t100:.1f} s（320 N·m / 1.3 t 的后驱车应在 5~10 s）")
    reached = top is not None
    dev = abs(top.speed_kmh / v_top - 1.0) if reached else 1.0
    c.check(reached and dev < 0.03 and top.gear == 5,
            f"极速 {top.speed_kmh if reached else 0.0:.0f} km/h（{top.gear if reached else '-'} 挡）"
            f"vs 解析值 sqrt((五挡驱动力−滚阻)/cd_a) = {v_top:.0f} km/h，偏差 {dev:.1%}")

    # 0.6 油门到 100 km/h（轮胎咬合、不打滑）：转速 = 轮速 × 变速比 × 主减速比
    sim = ModelSim()
    out = drive_until(sim, lambda o: o.speed_kmh >= 100.0, max_s=45.0, throttle=0.6)
    rpm_expect = (out.speed_kmh / 3.6 / cfg.wheel_radius * cfg.gear_ratios[out.gear - 1]
                  * cfg.final_drive * 60 / (2 * math.pi))
    rpm_err = abs(out.rpm / rpm_expect - 1.0)
    c.check(out.slip < 0.3 and rpm_err < 0.03,
            f"0.6 油门 100 km/h（{out.gear} 挡，slip {out.slip:.2f}）转速由 轮速×变速比×主减速比 给出 "
            f"{rpm_expect:.0f} rpm，模型输出偏差 {rpm_err:.1%}")

    # 转向线性度：35 km/h 滑行，方向 0.12 与 0.24 的稳态横摆角速度之比应≈2
    yaw = []
    for steer in (0.12, 0.24):
        sim = ModelSim()
        sim.run(6.0, lambda t, o: (0.5 if (o is None or o.speed_kmh < 35.0) else 0.0, 0.0, 0.0))
        vals = [sim.step(0.0, 0.0, steer).yaw_rate for _ in range(int(2.0 / DT))]
        yaw.append(sum(vals[1000:]) / 1000)
    c.check(abs(yaw[1] / yaw[0] - 2.0) < 0.1, f"转向线性：方向翻倍，稳态横摆角速度之比 {yaw[1] / yaw[0]:.2f}（应≈2）")

    # 100 km/h 抱死制动距离 vs v²/(2·(滑动水平·μ·g + 空气与滚阻))
    sim = ModelSim()
    drive_until(sim, lambda o: o.speed_kmh >= 100.0, max_s=30.0, throttle=1.0)
    to_neutral(sim)
    v0, d_sim = stop_distance(sim)
    # 平均减速度 ≈ 滑动水平 × μ·g + 空气阻力（线性减速时 v² 的平均值 = v0²/3）与滚阻
    decel = magic(9.0, cfg.pacejka_b, cfg.pacejka_c, cfg.pacejka_e) * cfg.mu_scale[0] * GRAV
    decel += (cfg.cd_a * v0 ** 2 / 3 + cfg.rolling_res * sim.weight) / mass(sim)
    d_theory = v0 ** 2 / (2 * decel)
    c.check(abs(d_sim / d_theory - 1.0) < 0.06,
            f"100 km/h 空挡抱死制动距离 {d_sim:.1f} m vs 理论 {d_theory:.1f} m（偏差 {abs(d_sim / d_theory - 1.0):.1%}）")


def main():
    c = Checker("对照检查")
    coast_and_grade(c)
    load_transfer(c)
    surface_limits(c)
    performance(c)
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
