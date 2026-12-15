"""AC6：实时性——1000 个模型步（1 s 模拟时间 @1 ms）经 ctypes 的总耗时 < 20 ms。

用法：python host-pc/tools/verify_model_realtime.py
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.binding import (  # noqa: E402
    VehModelCore, vehicle_model_default_config, VehModelPedals,
)

STEPS = 1000


def main():
    core = VehModelCore(ROOT / "build" / "vehicle-model" / "Release" / "veh_model.dll")
    core.init(vehicle_model_default_config())
    ped = VehModelPedals(throttle=0.6, brake=0.0, steer=0.0, gear_request=0,
                         auto_gearbox=True, surface=0, running=True, cranking=False)
    t0 = time.perf_counter()
    for _ in range(STEPS):
        core.set_pedals(ped)
        core.step()
        core.read_out()
    elapsed = (time.perf_counter() - t0) * 1000.0
    print(f"{STEPS} 个模型步（1 s 模拟时间）总耗时 {elapsed:.2f} ms（上限 20 ms）")
    if elapsed < 20.0:
        print("AC6 PASS")
        return 0
    print("AC6 FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
