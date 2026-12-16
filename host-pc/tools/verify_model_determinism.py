"""AC3：车辆模型确定性——同一段踏板/转向序列跑两遍，输出逐位相同。

用法：python host-pc/tools/verify_model_determinism.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.binding import (  # noqa: E402
    VehModelCore, vehicle_model_default_config, VehModelPedals, VEH_MODEL_DT,
)

STEPS = 5000


def sequence(core):
    outs = []
    for i in range(STEPS):
        t = i * VEH_MODEL_DT
        throttle = 1.0 if t < 3.0 else 0.3
        brake = 0.8 if 2.0 < t < 2.5 else 0.0
        steer = 0.4 if 1.0 < t < 3.5 else 0.0
        core.set_pedals(VehModelPedals(
            throttle=throttle, brake=brake, steer=steer, gear_request=0,
            auto_gearbox=True, surface=0, running=True, cranking=False))
        core.step()
        out = core.read_out()
        outs.append((out.rpm, out.speed_kmh, out.slip, out.lateral_g,
                     out.yaw_rate, out.fz[0], out.fz[1], out.fz[2], out.fz[3], out.gear))
    return outs


def main():
    core = VehModelCore(ROOT / "build" / "vehicle-model" / "Release" / "veh_model.dll")
    if core.init(vehicle_model_default_config()) != 0:
        print("init FAIL")
        return 1
    a = sequence(core)
    core.init(vehicle_model_default_config())
    b = sequence(core)
    bad = sum(1 for x, y in zip(a, b) if x != y)
    print(f"{STEPS} 步，逐位不一致的采样点：{bad}")
    if bad == 0:
        print("AC3 PASS")
        return 0
    print("AC3 FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
