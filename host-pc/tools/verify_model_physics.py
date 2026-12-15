"""AC2：车辆模型物理合理性断言（载荷转移/滑移/换挡/抱死/转弯/路面）。

用法：python host-pc/tools/verify_model_physics.py
"""
import ctypes
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.binding import (  # noqa: E402
    VehModelCore, vehicle_model_default_config, VehModelPedals, VehModelOut, VEH_MODEL_DT,
)

FAILS = []


def check(cond, msg):
    print(("PASS: " if cond else "FAIL: ") + msg)
    if not cond:
        FAILS.append(msg)


def run(core, pedals_fn, seconds):
    """逐步设踏板并推进模型；每步让 DLL 直接写入独立快照，避免共享缓冲别名。"""
    steps = int(seconds / VEH_MODEL_DT)
    outs = []
    for _ in range(steps):
        core.set_pedals(pedals_fn())
        core.step()
        snap = VehModelOut()
        core.dll.veh_model_out(core._ptr, ctypes.byref(snap))
        outs.append(snap)
    return outs


def pedals(throttle, brake=0.0, steer=0.0, surface=0):
    return VehModelPedals(throttle=throttle, brake=brake, steer=steer, gear_request=0,
                          auto_gearbox=True, surface=surface, running=True, cranking=False)


def main():
    core = VehModelCore(ROOT / "build" / "vehicle-model" / "Release" / "veh_model.dll")
    core.init(vehicle_model_default_config())

    # 1) 全油门起步：驱动轮打滑（slip>0.3），2 秒内车速 > 15 km/h
    outs = run(core, lambda: pedals(1.0), 2.0)
    check(max(o.slip for o in outs) > 0.3, "起步打滑（slip 峰值 > 0.3）")
    check(outs[-1].speed_kmh > 15.0, "全油门 2 秒车速 > 15 km/h（烧胎起步滑动 μ < 峰值 μ）")

    # 2) 自动换挡：0.7 油门 15 s，挡位至少升 1 次
    core.init(vehicle_model_default_config())
    outs = run(core, lambda: pedals(0.7), 15.0)
    gears = [o.gear for o in outs]
    shifts = sum(1 for a, b in zip(gears, gears[1:]) if b > a)
    check(shifts >= 1, f"自动升挡 {shifts} 次（≥1）")
    check(max(o.rpm for o in outs) >= 5500.0, "换挡前转速爬到 5500 以上")

    # 3) 刹车抱死：重置后全油门 6 s，踩死刹车 3 s → slip ≥ 0.9 且车速下降过半
    core.init(vehicle_model_default_config())
    run(core, lambda: pedals(1.0), 6.0)
    v0 = core.read_out().speed_kmh
    outs = run(core, lambda: pedals(0.0, brake=1.0), 3.0)
    check(max(o.slip for o in outs[:600]) >= 0.9, "刹车抱死 slip ≥ 0.9")
    check(outs[-1].speed_kmh < v0 * 0.5,
          f"制动使车速下降过半（{v0:.0f} → {outs[-1].speed_kmh:.0f} km/h）")

    # 4) 转弯：约 35 km/h 左转 → 载荷右移 + 侧向加速度
    core.init(vehicle_model_default_config())
    run(core, lambda: pedals(1.0 if core.read_out().speed_kmh < 35.0 else 0.0), 6.0)
    outs = run(core, lambda: pedals(0.3, steer=0.25), 2.0)
    check(max(o.lateral_g for o in outs) > 0.05, "转弯产生侧向加速度（>0.05 g）")
    mid = outs[len(outs) // 2]
    check(mid.fz[1] + mid.fz[3] > mid.fz[0] + mid.fz[2], "左转载荷右移")

    # 5) 路面：油门 0.3 起步，冰面驱动力超过冰面附着极限持续打滑，沥青不打滑
    core.init(vehicle_model_default_config())
    ice_outs = run(core, lambda: pedals(0.3, surface=3), 1.5)
    core.init(vehicle_model_default_config())
    asp_outs = run(core, lambda: pedals(0.3, surface=0), 1.5)
    ice_avg = sum(o.slip for o in ice_outs) / max(len(ice_outs), 1)
    asp_avg = sum(o.slip for o in asp_outs) / max(len(asp_outs), 1)
    check(ice_avg > asp_avg, f"冰面平均滑移 > 沥青（冰 {ice_avg:.3f} vs 沥青 {asp_avg:.3f}）")

    if FAILS:
        print("AC2 FAIL")
        return 1
    print("AC2 PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
