"""ctypes 绑定：加载 synth-core 的 veh_sound.dll，镜像 C 结构体与入口函数。

核心的状态由宿主按 veh_synth_state_bytes() 分配，这里只保存不透明缓冲；
所有数值访问都走 C 函数，结构体布局与 synth-core/include/veh_sound/veh_synth.h 一一对应。
"""
import ctypes
import json
import math
from pathlib import Path

VEH_SOUND_FORMAT_VERSION = 1
SURFACES = ["asphalt", "asphalt_wet", "cobble", "ice", "dirt", "gravel", "grass"]


class VehSoundInput(ctypes.Structure):
    _fields_ = [
        ("rpm", ctypes.c_float),
        ("throttle", ctypes.c_float),
        ("speed", ctypes.c_float),
        ("slip", ctypes.c_float),
        ("slip_angle", ctypes.c_float),
        ("surface", ctypes.c_int),
        ("grass", ctypes.c_bool),
        ("running", ctypes.c_bool),
        ("cranking", ctypes.c_bool),
        ("stall", ctypes.c_float),
    ]


class VehSoundPreset(ctypes.Structure):
    _fields_ = [
        ("format_version", ctypes.c_uint32),
        ("rpm_limit", ctypes.c_float),
        ("engine_gain", ctypes.c_float),
        ("tire_gain", ctypes.c_float),
        ("skid_threshold", ctypes.c_float),
        ("skid_pitch_mode", ctypes.c_int),
        ("surface_gain", ctypes.c_float * 7),
    ]


def default_preset() -> VehSoundPreset:
    """缺省 preset，数值与核心里的 DefaultPreset 一致（surf_gain 取自 BeamNG 的路面音量比）。"""
    return VehSoundPreset(
        format_version=VEH_SOUND_FORMAT_VERSION,
        rpm_limit=6300.0,
        engine_gain=1.0,
        tire_gain=1.0,
        skid_threshold=0.4,
        skid_pitch_mode=0,
        surface_gain=(ctypes.c_float * 7)(1.0, 1.67, 1.67, 1.67, 2.0, 1.6, 1.6),
    )


def preset_from_file(path) -> VehSoundPreset:
    """从 JSON 读 preset 并校验；不合法时抛 ValueError（调用方决定是否回退默认）。"""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format_version") != VEH_SOUND_FORMAT_VERSION:
        raise ValueError(f"format_version 不支持: {data.get('format_version')}")
    for key in ("rpm_limit", "engine_gain", "tire_gain", "skid_threshold"):
        value = float(data[key])
        if not math.isfinite(value):
            raise ValueError(f"{key} 不是有限数")
    surface_gain = data.get("surface_gain")
    if not isinstance(surface_gain, list) or len(surface_gain) != 7:
        raise ValueError("surface_gain 需要 7 个元素")
    preset = VehSoundPreset(
        format_version=int(data["format_version"]),
        rpm_limit=float(data["rpm_limit"]),
        engine_gain=float(data["engine_gain"]),
        tire_gain=float(data["tire_gain"]),
        skid_threshold=float(data["skid_threshold"]),
        skid_pitch_mode=int(data.get("skid_pitch_mode", 0)),
        surface_gain=(ctypes.c_float * 7)(*map(float, surface_gain)),
    )
    # 数值范围由核心二次校验（veh_synth_set_preset 返回 <0 即无效）
    return preset


def preset_with_headroom(preset: VehSoundPreset, gain: float) -> VehSoundPreset:
    """引擎与轮胎两路增益同乘 gain（0~1）：在核心的硬限幅之前整体让出 headroom。
    核心把混音结果钳在 ±1，多路叠加超过满刻度就是硬削波。"""
    out = VehSoundPreset.from_buffer_copy(preset)
    out.engine_gain = min(2.0, preset.engine_gain * gain)
    out.tire_gain = min(2.0, preset.tire_gain * gain)
    return out


class VehSoundCore:
    """DLL 句柄 + 状态缓冲。render_into 直接写进宿主给的 numpy 数组，音频回调零拷贝。"""

    def __init__(self, dll_path):
        self.dll = ctypes.CDLL(str(dll_path))
        d = self.dll
        d.veh_synth_state_bytes.restype = ctypes.c_int
        d.veh_synth_state_bytes.argtypes = []
        d.veh_synth_init.restype = ctypes.c_int
        d.veh_synth_init.argtypes = [ctypes.c_void_p]
        d.veh_synth_set_preset.restype = ctypes.c_int
        d.veh_synth_set_preset.argtypes = [ctypes.c_void_p, ctypes.POINTER(VehSoundPreset)]
        d.veh_synth_set_skid_sample.restype = None
        d.veh_synth_set_skid_sample.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_float), ctypes.c_int]
        d.veh_synth_render.restype = ctypes.c_int
        d.veh_synth_render.argtypes = [ctypes.c_void_p, ctypes.POINTER(VehSoundInput), ctypes.POINTER(ctypes.c_float), ctypes.c_int]
        d.veh_synth_last_fault.restype = ctypes.c_int
        d.veh_synth_last_fault.argtypes = [ctypes.c_void_p]

        self._buf = (ctypes.c_char * d.veh_synth_state_bytes())()
        self._ptr = ctypes.cast(self._buf, ctypes.c_void_p)
        if d.veh_synth_init(self._ptr) != 0:
            raise RuntimeError("veh_synth_init 失败")

    def set_preset(self, preset: VehSoundPreset) -> int:
        return self.dll.veh_synth_set_preset(self._ptr, ctypes.byref(preset))

    def set_skid_sample(self, samples) -> None:
        """samples: numpy float32 一维数组，调用期间必须保持存活。"""
        import numpy as np

        arr = np.ascontiguousarray(samples, dtype=np.float32)
        self._skid_ref = arr  # 持引用防止回收
        self.dll.veh_synth_set_skid_sample(self._ptr, arr.ctypes.data_as(ctypes.POINTER(ctypes.c_float)), arr.size)

    def render_into(self, inp: VehSoundInput, out) -> int:
        """out: numpy float32 一维数组（长度 = 帧数），就地写入。"""
        return self.dll.veh_synth_render(
            self._ptr,
            ctypes.byref(inp),
            out.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            out.size,
        )

    def last_fault(self) -> int:
        return self.dll.veh_synth_last_fault(self._ptr)


# ---------------------------------------------------------------------------
# 车辆模型（veh_model.dll，计划 vehicle_model）：10 自由度整车 + Pacejka 轮胎
# ---------------------------------------------------------------------------

VEH_MODEL_FORMAT_VERSION = 1
VEH_MODEL_DT = 0.001  # 模型固定步长 1 ms（C 侧 VEH_MODEL_DT）
VEH_MODEL_SURFACES = SURFACES  # 路面枚举顺序与声音核心一致


class VehModelConfig(ctypes.Structure):
    _fields_ = [
        ("format_version", ctypes.c_uint32),
        ("mass_sprung", ctypes.c_float), ("mass_unsprung", ctypes.c_float),
        ("a", ctypes.c_float), ("b", ctypes.c_float), ("track_width", ctypes.c_float),
        ("cg_height", ctypes.c_float), ("wheel_radius", ctypes.c_float),
        ("Iz", ctypes.c_float), ("Iw", ctypes.c_float),
        ("Ixx_roll", ctypes.c_float), ("Iyy_pitch", ctypes.c_float),
        ("gear_ratios", ctypes.c_float * 5), ("reverse_ratio", ctypes.c_float),
        ("final_drive", ctypes.c_float), ("Ie", ctypes.c_float),
        ("clutch_capacity", ctypes.c_float), ("max_torque", ctypes.c_float),
        ("idle_rpm", ctypes.c_float), ("shift_up_rpm", ctypes.c_float),
        ("shift_down_rpm", ctypes.c_float), ("rpm_limit", ctypes.c_float),
        ("pacejka_b", ctypes.c_float), ("pacejka_c", ctypes.c_float), ("pacejka_e", ctypes.c_float),
        ("peak_slip_ratio", ctypes.c_float), ("peak_slip_angle_rad", ctypes.c_float),
        ("mu_scale", ctypes.c_float * 7),
        ("k_spring", ctypes.c_float * 4), ("c_damper", ctypes.c_float * 4),
        ("brake_torque_front", ctypes.c_float), ("brake_torque_rear", ctypes.c_float),
        ("max_steer_deg", ctypes.c_float), ("steer_rate", ctypes.c_float),
        ("cd_a", ctypes.c_float), ("rolling_res", ctypes.c_float), ("road_grade", ctypes.c_float),
        ("driven_axle", ctypes.c_int),
    ]


class VehModelPedals(ctypes.Structure):
    _fields_ = [
        ("throttle", ctypes.c_float), ("brake", ctypes.c_float), ("steer", ctypes.c_float),
        ("gear_request", ctypes.c_int), ("auto_gearbox", ctypes.c_bool),
        ("surface", ctypes.c_int), ("running", ctypes.c_bool), ("cranking", ctypes.c_bool),
    ]


class VehModelOut(ctypes.Structure):
    _fields_ = [
        ("rpm", ctypes.c_float), ("speed_kmh", ctypes.c_float), ("slip", ctypes.c_float),
        ("lateral_g", ctypes.c_float), ("yaw_rate", ctypes.c_float),
        ("wx", ctypes.c_float * 4), ("fz", ctypes.c_float * 4), ("gear", ctypes.c_int),
        ("clutch_engaged", ctypes.c_bool), ("running", ctypes.c_bool),
    ]


def vehicle_model_default_config() -> VehModelConfig:
    """缺省整车参数（与 C 侧测试的 default_config 相同量级）。"""
    f = ctypes.c_float
    return VehModelConfig(
        format_version=VEH_MODEL_FORMAT_VERSION,
        mass_sprung=f(1150.0), mass_unsprung=f(40.0), a=f(1.1), b=f(1.4),
        track_width=f(1.5), cg_height=f(0.5), wheel_radius=f(0.31),
        Iz=f(1800.0), Iw=f(1.2), Ixx_roll=f(550.0), Iyy_pitch=f(1600.0),
        gear_ratios=(f * 5)(3.4, 2.0, 1.4, 1.0, 0.8), reverse_ratio=f(3.2),
        final_drive=f(3.9), Ie=f(0.25), clutch_capacity=f(350.0), max_torque=f(320.0),
        idle_rpm=f(900.0), shift_up_rpm=f(5600.0), shift_down_rpm=f(1800.0), rpm_limit=f(7200.0),
        pacejka_b=f(9.0), pacejka_c=f(1.5), pacejka_e=f(0.96),
        peak_slip_ratio=f(0.11), peak_slip_angle_rad=f(0.14),
        mu_scale=(f * 7)(1.0, 0.75, 0.85, 0.3, 0.6, 0.55, 0.45),
        k_spring=(f * 4)(45000.0, 45000.0, 45000.0, 45000.0),
        c_damper=(f * 4)(2200.0, 2200.0, 2200.0, 2200.0),
        brake_torque_front=f(1400.0), brake_torque_rear=f(900.0),
        max_steer_deg=f(30.0), steer_rate=f(120.0),
        cd_a=f(0.65), rolling_res=f(0.013), road_grade=f(0.0), driven_axle=1,
    )


class VehModelCore:
    """veh_model.dll 的薄封装：状态缓冲由本类持有，踏板与输出经 ctypes 传递。"""

    def __init__(self, dll_path):
        self.dll = ctypes.CDLL(str(dll_path))
        d = self.dll
        d.veh_model_state_bytes.restype = ctypes.c_int
        d.veh_model_state_bytes.argtypes = []
        d.veh_model_init.restype = ctypes.c_int
        d.veh_model_init.argtypes = [ctypes.c_void_p, ctypes.POINTER(VehModelConfig)]
        d.veh_model_set_pedals.restype = ctypes.c_int
        d.veh_model_set_pedals.argtypes = [ctypes.c_void_p, ctypes.POINTER(VehModelPedals)]
        d.veh_model_step.restype = ctypes.c_int
        d.veh_model_step.argtypes = [ctypes.c_void_p]
        d.veh_model_out.restype = None
        d.veh_model_out.argtypes = [ctypes.c_void_p, ctypes.POINTER(VehModelOut)]
        d.veh_model_last_fault.restype = ctypes.c_int
        d.veh_model_last_fault.argtypes = [ctypes.c_void_p]
        self._buf = (ctypes.c_char * d.veh_model_state_bytes())()
        self._ptr = ctypes.cast(self._buf, ctypes.c_void_p)
        self.out = VehModelOut()

    def init(self, cfg: VehModelConfig) -> int:
        return self.dll.veh_model_init(self._ptr, ctypes.byref(cfg))

    def set_pedals(self, ped: VehModelPedals) -> int:
        return self.dll.veh_model_set_pedals(self._ptr, ctypes.byref(ped))

    def step(self) -> int:
        return self.dll.veh_model_step(self._ptr)

    def read_out(self) -> VehModelOut:
        self.dll.veh_model_out(self._ptr, ctypes.byref(self.out))
        return self.out

    def last_fault(self) -> int:
        return self.dll.veh_model_last_fault(self._ptr)
