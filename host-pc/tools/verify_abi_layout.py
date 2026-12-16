"""ABI 布局核对：ctypes 里手写的结构体镜像（vehsound_host.binding）必须与 C 头文件逐字段一致。

字段偏移错位——尤其是同类型字段互换，比如 a 与 b、前后制动转矩——NaN 注入那类测试发现不了
（每个字段单独置 NaN，C 侧校验的仍是"某个字段是 NaN"）。这里让编译器说话：
用 MSVC 编译一个小程序，打印每个结构体的 sizeof、每个字段的 offsetof/sizeof 和头文件里的常量/枚举，
与 ctypes 的定义对比。生成的源文件和可执行文件在 build/abi_check/（不进库）。

用法：python host-pc/tools/verify_abi_layout.py   （需要 MSVC；找不到时输出 SKIP）
"""
import ctypes
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sim_harness import Checker  # noqa: E402
from vehsound_host import binding  # noqa: E402

WORK = ROOT / "build" / "abi_check"
INCLUDES = ("synth-core/include", "synth-core/third_party/gj26/include", "vehicle-model/include")
STRUCTS = ("VehSoundInput", "VehSoundPreset", "VehModelConfig", "VehModelPedals", "VehModelOut")
CONSTANTS = (  # (C 里的名字, ctypes 侧的取值函数, C 打印格式；f32 = 头文件里的 float 字面量，按 32 位浮点比)
    ("VEH_SOUND_FORMAT_VERSION", lambda: binding.VEH_SOUND_FORMAT_VERSION, "u"),
    ("VEH_MODEL_FORMAT_VERSION", lambda: binding.VEH_MODEL_FORMAT_VERSION, "u"),
    # 头文件里是 0.001f：与双精度的 0.001 差 5e-8，对 1 ms 步长没有影响，按 32 位浮点比
    ("VEH_MODEL_DT", lambda: binding.VEH_MODEL_DT, "f32"),
    ("VEH_MODEL_WHEELS", lambda: len(binding.VehModelOut().wx), "d"),
    ("VEH_MODEL_SURFACES", lambda: len(binding.SURFACES), "d"),
    ("VEH_MODEL_GEAR_COUNT", lambda: len(binding.vehicle_model_default_config().gear_ratios), "d"),
    ("VEH_SURFACE_COUNT", lambda: len(binding.default_preset().surface_gain), "d"),
    ("VEH_MODEL_SURFACE_GRASS", lambda: binding.SURFACES.index("grass"), "d"),
    ("VEH_MODEL_SURFACE_ICE", lambda: binding.SURFACES.index("ice"), "d"),
    ("VEH_MODEL_AXLE_REAR", lambda: binding.vehicle_model_default_config().driven_axle, "d"),
)


def find_msvc():
    """用 vswhere 找最新的带 x64 工具链的 VS，返回 vcvars64.bat 的路径；找不到返回 None。"""
    vswhere = (Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
               / "Microsoft Visual Studio" / "Installer" / "vswhere.exe")
    if not vswhere.exists():
        return None
    found = subprocess.run(
        [str(vswhere), "-latest", "-products", "*", "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
         "-property", "installationPath"],
        capture_output=True, text=True)
    root = found.stdout.strip().splitlines()[0] if found.stdout.strip() else ""
    vcvars = Path(root) / "VC" / "Auxiliary" / "Build" / "vcvars64.bat"
    return vcvars if root and vcvars.exists() else None


def c_source():
    lines = [
        "#include <stddef.h>",
        "#include <stdio.h>",
        '#include "veh_sound/veh_synth.h"',
        '#include "veh_model/veh_model.h"',
        "int main(void)",
        "{",
    ]
    for name in STRUCTS:
        cls = getattr(binding, name)
        lines.append(f'    printf("SIZE {name} %zu\\n", sizeof({name}));')
        for field, _ in cls._fields_:
            lines.append(f'    printf("FIELD {name} {field} %zu %zu\\n", offsetof({name}, {field}), '
                         f'sizeof((({name} *)0)->{field}));')
    for c_name, _, kind in CONSTANTS:
        fmt = "%.9g" if kind == "f32" else "%" + kind
        lines.append(f'    printf("CONST {c_name} {fmt}\\n", {c_name});')
    lines += ["    return 0;", "}"]
    return "\n".join(lines) + "\n"


def compile_and_run(source, vcvars):
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "abi_dump.c").write_text(source, encoding="utf-8")
    includes = " ".join(f'/I"{inc}"' for inc in INCLUDES)
    # 写成批处理再执行：路径全用相对形式（仓库目录名含中文），也免去经 subprocess 传引号给 cmd 的转义问题
    script = "\n".join([
        "@echo off",
        f'call "{vcvars}" >nul || exit /b 1',
        f"cl /nologo /W3 {includes} build\\abi_check\\abi_dump.c /Fo:build\\abi_check\\ /Fe:build\\abi_check\\abi_dump.exe",
        "",
    ])
    (WORK / "run.bat").write_text(script, encoding="ascii", errors="replace")
    build = subprocess.run(["cmd", "/c", r"build\abi_check\run.bat"], capture_output=True, text=True, cwd=ROOT,
                           errors="replace")
    if build.returncode != 0:
        raise RuntimeError("编译失败：\n" + build.stdout + build.stderr)
    return subprocess.run([str(WORK / "abi_dump.exe")], capture_output=True, text=True, check=True).stdout


def main():
    c = Checker("ABI 布局")
    vcvars = find_msvc()
    if vcvars is None:
        print("SKIP: ABI 布局（找不到 MSVC：需要 vswhere 与 x64 工具链）")
        return 0
    sizes, fields, consts = {}, {}, {}
    for line in compile_and_run(c_source(), vcvars).splitlines():
        parts = line.split()
        if parts[0] == "SIZE":
            sizes[parts[1]] = int(parts[2])
        elif parts[0] == "FIELD":
            fields[(parts[1], parts[2])] = (int(parts[3]), int(parts[4]))
        elif parts[0] == "CONST":
            consts[parts[1]] = float(parts[2])

    total = 0
    for name in STRUCTS:
        cls = getattr(binding, name)
        bad = []
        for field, typ in cls._fields_:
            mine = (getattr(cls, field).offset, ctypes.sizeof(typ))
            if fields[(name, field)] != mine:
                bad.append(f"{field}: C {fields[(name, field)]} 对 ctypes {mine}")
        total += len(cls._fields_)
        c.check(ctypes.sizeof(cls) == sizes[name] and not bad,
                f"{name}：sizeof {ctypes.sizeof(cls)} = C {sizes[name]}，{len(cls._fields_)} 个字段的偏移/大小逐一对上"
                + ("；不符：" + "；".join(bad) if bad else ""))
    for c_name, value, kind in CONSTANTS:
        mine, theirs = value(), consts[c_name]
        same = (float(np.float32(mine)) == float(np.float32(theirs))) if kind == "f32" else mine == theirs
        c.check(same, f"{c_name}：ctypes 侧 {mine:g} = 头文件 {theirs:g}")
    print(f"共核对 {len(STRUCTS)} 个结构体、{total} 个字段、{len(CONSTANTS)} 个常量/枚举")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
