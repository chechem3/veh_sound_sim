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
