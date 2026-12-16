"""音频耦合：渲染出来的声音是否真的跟着车辆模型走。

模型 → 声音核心 → 音频数据，从音频本身往回核对（无头，不出声）：
  叠加性        完整混音 = 引擎层 + 轮胎层（线性叠加，才可以把轮胎层精确分离出来）
  音高 ↔ 转速   四缸四冲程点火基频 = rpm/30 Hz；用谐波和从频谱里找回来，与模型 rpm 对比
  滑胎声 ↔ 滑移 轮胎层包络对 slip：阈值以下无声、起叫/收叫的时刻、幅度与增益曲线成比例
  路噪 ↔ 车速   熄火滑行时引擎无声、无滑移，只剩路噪，幅度应与车速成正比
  起动机        起动时有 160 Hz 起动机啸叫，没起动之前与着火之后都没有
  长时间驾驶    随机驾驶 10 分钟过完整管线，逐步查模型不变量、逐块查渲染错误 / NaN / 削波
用法：python host-pc/tools/verify_audio_coupling.py
"""
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import render_scenarios as scenes  # noqa: E402  复用 AC7 的工况踏板脚本
from sim_harness import Checker, ModelSim, violations  # noqa: E402
from vehsound_host.binding import (  # noqa: E402
    SURFACES, VEH_MODEL_DT, VehModelCore, VehSoundCore, VehSoundInput, VehSoundPreset,
    default_preset, preset_from_file,
)
from vehsound_host.input import RPM_IDLE, ModelInput  # noqa: E402
from vehsound_host.main import load_skid_sample, model_config, model_preset  # noqa: E402

SR = scenes.SR
BLOCK = scenes.BLOCK  # 441 帧 = 10 ms
BLOCK_S = BLOCK / SR
SOUND_DLL, MODEL_DLL = scenes.SOUND_DLL, scenes.MODEL_DLL
SKID = load_skid_sample(scenes.SKID_SAMPLE)
SKID_RMS = float(np.sqrt(np.mean(SKID.astype(np.float64) ** 2)))
NFFT = 1 << 17  # 0.34 Hz 的谱线间隔，足够在 30 Hz 的谐波间隔里分辨每根线
FREQS = np.fft.rfftfreq(NFFT, 1.0 / SR)

TIRE_CUTOFF_HZ = 30.0      # 轮胎层增益平滑的截止频率（veh_tire.c）
STARTER_HZ = 160.0         # 起动机啸叫频率（gj26）
FIRE_HZ_PER_RPM = 1.0 / 30.0  # 四缸四冲程：每转两次点火，点火频率 = rpm / 30 Hz
GRASS = ("dirt", "gravel", "grass")

# ---- 模型驱动与渲染 ----

def base_preset(preset_path=None):
    """应用启动时读到的 preset（未做任何增益处理）。"""
    return preset_from_file(preset_path) if preset_path else default_preset()


class Drive:
    """用真实的 ModelInput（与键盘驾驶同一条路径）推进模型；每 10 ms 记一块声音输入和模型状态。"""

    def __init__(self, preset_path=None):
        model = VehModelCore(MODEL_DLL)
        if model.init(model_config(base_preset(preset_path))) != 0:
            raise RuntimeError("车辆模型初始化失败")
        self.src = ModelInput(model)
        self.inputs = []
        self.rpm, self.speed, self.slip, self.throttle, self.surface = [], [], [], [], []

    def run(self, seconds, pedal_fn):
        """pedal_fn(t) -> (油门, 刹车, 转向, 路面, 运转, 起动)，与 render_scenarios 的工况脚本同约定。"""
        src = self.src
        for i in range(int(round(seconds / BLOCK_S))):
            th, br, st, surf, running, cranking = pedal_fn(i * BLOCK_S)
            src.throttle, src.brake, src.steer = th, br, st
            src.surface, src.running, src.cranking = surf, running, cranking
            self.inputs.append(src.read(BLOCK_S))
            self.rpm.append(src.rpm)
            self.speed.append(src.speed_kmh)
            self.slip.append(src.slip)
            self.throttle.append(src.throttle)
            self.surface.append(src.surface)
        return self


def render(inputs, preset):
    """把一串声音输入渲染成 float32；返回 (数据, 被核心拒绝的块数)。"""
    core = VehSoundCore(SOUND_DLL)
    if core.set_preset(preset) != 0:
        raise RuntimeError("声音核心拒绝了 preset")
    core.set_skid_sample(SKID)
    buf = np.zeros(len(inputs) * BLOCK, dtype=np.float32)
    errors = 0
    for i, sound_input in enumerate(inputs):
        errors += core.render_into(sound_input, buf[i * BLOCK:(i + 1) * BLOCK]) != 0
    return buf, errors


def with_gains(preset, **gains):
    out = VehSoundPreset.from_buffer_copy(preset)
    for name, value in gains.items():
        setattr(out, name, value)
    return out


def layers(c, label, inputs, preset_path=None):
    """同一串输入渲染三遍：完整 / 只留引擎 / 只留轮胎。返回 (完整, 引擎层, 轮胎层, preset)。
    preset 的处理同 --input model（headroom、路面增益上限）。"""
    base = model_preset(base_preset(preset_path))
    full, errors = render(inputs, base)
    engine, _ = render(inputs, with_gains(base, tire_gain=0.0))
    tire, _ = render(inputs, with_gains(base, engine_gain=0.0))
    gap = float(np.max(np.abs(full - engine - tire)))
    peak = float(np.max(np.abs(full)))
    c.check(errors == 0 and bool(np.all(np.isfinite(full))), f"{label}：渲染无错误、无 NaN（{len(inputs)} 块）")
    c.check(gap < 1e-5, f"{label}：完整混音 = 引擎层 + 轮胎层（最大偏差 {gap:.1e}）")
    c.check(peak < 0.999, f"{label}：完整混音不削波（峰值 {peak:.3f}）")
    return full, engine, tire, base


def block_rms(x):
    """每 10 ms 块的 RMS，与模型轨迹逐块对齐。"""
    x = np.asarray(x, dtype=np.float64)
    return np.sqrt(np.mean(x[: len(x) // BLOCK * BLOCK].reshape(-1, BLOCK) ** 2, axis=1))


def first_and_last(mask):
    idx = np.flatnonzero(mask)
    return (int(idx[0]), int(idx[-1])) if idx.size else (None, None)


# ---- 音高：谐波和法估基频 ----

def fundamental(x, fmin=20.0, fmax=400.0, harmonics=6):
    """在 [fmin, fmax] 里找使 k·f（k=1..harmonics）处频谱幅度均值最大的 f。返回 (f0, 对比度)。

    排气共振是被点火脉冲串激发的，最强的一根谱线不一定在基频上（可能是 3~5 次谐波），
    所以不能"找最强峰"，要看整串谐波是否对齐。对比度 = 峰值 / 整个网格的中位数，用来区分"有基频"和白噪声。
    """
    x = np.asarray(x, dtype=np.float64)
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x)), NFFT))
    freqs = np.fft.rfftfreq(NFFT, 1.0 / SR)
    grid = np.arange(fmin, fmax, 0.2)
    score = np.zeros(len(grid))
    for k in range(1, harmonics + 1):
        score += np.interp(grid * k, freqs, spec)
    score /= harmonics
    i = int(np.argmax(score))
    return float(grid[i]), float(score[i] / np.median(score))


def pitch_error(f0, rpm):
    """测得的基频相对"点火频率 rpm/30"的误差；gj26 给四个气缸设了不同增益（CYLINDER_GAIN），
    声音的真实周期是一个发动机循环（2 转），所以曲轴每转一次的 rpm/60 也是一根真实的谱线，
    6300 rpm 附近它正好落在 95 Hz 排气共振上被放大。两种都对，取误差小的那个。"""
    fire = rpm * FIRE_HZ_PER_RPM
    return min(abs(f0 - fire) / fire, abs(f0 - fire * 0.5) / fire)


def estimator_selfcheck(c):
    """先验证估计器本身：基频缺失、带噪声的合成信号能找回基频；白噪声没有确定的基频。
    合成信号也带上逐缸差异（偶数次谐波强、奇数次弱），与真实引擎声同构。"""
    rng = np.random.default_rng(7)
    t = np.arange(int(0.4 * SR)) / SR
    worst, contrasts = 0.0, []
    for f0 in (30.0, 57.3, 123.4, 240.0):
        # 只放 2~6 次谐波（像排气共振把低次谐波压掉），奇数次减半，加白噪声
        x = sum(np.sin(2 * np.pi * f0 * k * t + k) / k * (1.0 if k % 2 == 0 else 0.4) for k in (2, 3, 4, 5, 6))
        x += 0.1 * rng.standard_normal(len(t))
        est, contrast = fundamental(x)
        worst = max(worst, abs(est - f0) / f0)
        contrasts.append(contrast)
    noise = max(fundamental(rng.standard_normal(len(t)))[1] for _ in range(5))
    c.check(worst < 0.01 and min(contrasts) > 2.0 * noise,
            f"估计器自检：基频缺失的合成信号找回基频（最大误差 {worst * 100:.2f}%），"
            f"对比度 谐波 {min(contrasts):.1f}~{max(contrasts):.1f} 对白噪声 {noise:.1f}")
    return 1.5 * noise  # 判定"有基频"的门槛


def track_pitch(audio, rpm, throttle, win_s=0.4, hop_s=0.1):
    """逐窗估基频。返回 [(窗内平均 rpm, 窗内 rpm 极差, 窗内平均油门, f0, 对比度)]。"""
    rpm, throttle = np.asarray(rpm), np.asarray(throttle)
    hop, win = int(round(hop_s / BLOCK_S)), int(round(win_s / BLOCK_S))
    rows = []
    for j in range(0, len(rpm) - win + 1, hop):
        f0, contrast = fundamental(audio[j * BLOCK:(j + win) * BLOCK])
        rows.append((float(np.mean(rpm[j:j + win])), float(np.ptp(rpm[j:j + win])),
                     float(np.mean(throttle[j:j + win])), f0, contrast))
    return rows


# (起始时刻, 目标车速 km/h)。自动挡按转速换挡，每个台阶落在一个固定挡位、转速稳定：
# 36 → 1 挡约 4900 rpm，65 → 2 挡约 4300，85 → 3 挡约 4000，110 → 约 5100，刹回 60 → 约 2800，最后停车怠速。
CRUISE_TARGETS = ((3.0, 36.0), (12.0, 65.0), (21.0, 85.0), (30.0, 110.0), (41.0, 60.0), (50.0, 0.0))
CRUISE_SECONDS = 58.0


def check_pitch(c, contrast_floor):
    d = Drive()
    src = d.src

    def pedal(t):
        if t < CRUISE_TARGETS[0][0]:
            return (0.0, 0.0, 0.0, 0, True, False)  # 怠速
        target = [v for t0, v in CRUISE_TARGETS if t >= t0][-1]
        speed = src.speed_kmh
        th = min(max(0.3 + 0.08 * (target - speed), 0.0), 1.0) if target > 0.0 else 0.0
        br = min(max(0.06 * (speed - target - 8.0), 0.0), 0.3) if speed > target + 8.0 else 0.0
        return (th, br, 0.0, 0, True, False)

    d.run(CRUISE_SECONDS, pedal)
    full, engine, _, base = layers(c, "定速巡航", d.inputs)
    rpm_limit = base.rpm_limit
    rows = track_pitch(engine, d.rpm, d.throttle)
    # 只取转速稳定的窗；避开低转大油门的"喘振"区（gj26 在那里叠加了曲轴半频的抖动，会干扰基频判定）
    stable = [r for r in rows if r[0] >= 800.0 and r[1] < 0.015 * r[0] and not (r[2] > 0.3 and r[0] < 1800.0)]
    levels = []
    for r in stable:
        if not levels or abs(r[0] - levels[-1]) > 0.08 * r[0]:
            levels.append(r[0])
    good, worst, missed, half_order = 0, 0.0, [], 0
    for mean_rpm, _, load, f0, contrast in stable:
        expected = min(mean_rpm, rpm_limit) * FIRE_HZ_PER_RPM
        # 怠速时 gj26 故意让转速 ±3% 游车（IDLE_WANDER），窗内平均值仍应回到模型转速
        tol = 0.04 if load < 0.05 else 0.02
        err = pitch_error(f0, min(mean_rpm, rpm_limit))
        worst = max(worst, err)
        half_order += abs(f0 - expected * 0.5) < abs(f0 - expected)
        if err <= tol and contrast >= contrast_floor:
            good += 1
        else:
            missed.append(f"{mean_rpm:.0f} rpm→测得 {f0:.1f} Hz（期望 {expected:.1f} 或其半频，对比度 {contrast:.1f}）")
    c.check(len(stable) >= 20 and len(levels) >= 5,
            f"音高↔转速：巡航台阶覆盖 {len(levels)} 个稳定转速档（" + "、".join(f"{x:.0f}" for x in levels) + " rpm）")
    c.check(good >= 0.95 * len(stable) and len(stable) > 0,
            f"音高↔转速：{good}/{len(stable)} 个稳定窗的基频 = rpm/30（其中 {half_order} 窗落在半频 rpm/60 上；"
            f"误差 ≤2%，怠速 ≤4%），最大误差 {worst * 100:.1f}%"
            + ("；不符：" + "；".join(missed[:4]) if missed else ""))


def check_engine_lines_under_skid(c, full, tire, rpm, rpm_limit, label):
    """滑胎声很响时（烧胎），完整混音里引擎的点火谱线仍应明显高出轮胎层在同一频率上的成分，
    否则发动机转速就被滑胎声盖住了。返回最差的窗里"高出 12 dB 以上"的谱线条数。"""
    rpm = np.asarray(rpm)
    hop, win = int(round(0.2 / BLOCK_S)), int(round(0.25 / BLOCK_S))

    def spectrum(buf, j):
        seg = buf[j * BLOCK:(j + win) * BLOCK].astype(np.float64)
        return np.abs(np.fft.rfft(seg * np.hanning(len(seg)), NFFT))

    def level(spec, f):
        return float(spec[(FREQS > f - 2.0) & (FREQS < f + 2.0)].max())

    worst = 6
    for j in range(int(0.6 / BLOCK_S), len(rpm) - win, hop):
        # 声音核心按 preset 的 rpm_limit 钳转速，谱线跟着被钳后的转速走
        f_fire = min(float(np.mean(rpm[j:j + win])), rpm_limit) * FIRE_HZ_PER_RPM
        mix, skid = spectrum(full, j), spectrum(tire, j)
        worst = min(worst, sum(level(mix, k * f_fire) > 4.0 * max(level(skid, k * f_fire), 1e-12)
                              for k in range(1, 7)))
    c.check(worst >= 2,
            f"{label}：滑胎声之上引擎点火谱线仍高出 12 dB 以上（最差的窗里有 {worst} 条）")


# ---- 滑胎声 ↔ 滑移 ----

def tire_gain_curve(slip, threshold):
    """按 veh_tire.c 的规则推算轮胎层增益：clamp((slip−阈值)/(1−阈值)) 经一阶平滑（块内目标值不变）。
    返回 (每块起点, 每块中点) 两个序列，未乘 preset 增益。"""
    half = 1.0 - math.exp(-2.0 * math.pi * TIRE_CUTOFF_HZ / SR) ** (BLOCK // 2)
    starts, mids, g = [], [], 0.0
    for s in slip:
        target = min(max((s - threshold) / (1.0 - threshold), 0.0), 1.0)
        mid = g + (target - g) * half
        starts.append(g)
        mids.append(mid)
        g = mid + (target - mid) * half
    return np.array(starts), np.array(mids)


def check_skid(c, index, preset_path=None):
    """一个工况的滑胎声核对；返回 (完整混音, 轮胎层, 模型转速序列, preset) 供别的检查复用。"""
    name, dur, _, pedal_fn = scenes.SCENARIOS[index]
    d = Drive(preset_path).run(dur, pedal_fn)
    full, engine, tire, base = layers(c, name, d.inputs, preset_path)
    thr = base.skid_threshold
    label = f"{name}（阈值 {thr:.2f}）" if preset_path else name
    m = block_rms(tire)
    slip = np.asarray(d.slip)
    starts, mids = tire_gain_curve(slip, thr)
    scale = base.tire_gain * float(np.mean([base.surface_gain[s] for s in d.surface]))
    g_mid = mids * scale

    quiet = (slip < thr) & (starts < 1e-4)  # 整块目标值为 0，且块起点增益已衰减到可忽略
    if quiet.any():
        c.check(float(m[quiet].max()) < 1e-5,
                f"{label}：滑移低于阈值时轮胎层完全无声（{int(quiet.sum())} 块，最大 RMS {float(m[quiet].max()):.1e}）")
    loud = mids > 0.5
    if loud.any():
        ratio = m[loud] / (g_mid[loud] * SKID_RMS)
        c.check(float(np.mean((ratio > 0.5) & (ratio < 1.8))) >= 0.8,
                f"{label}：轮胎层幅度与增益曲线成比例（{int(loud.sum())} 块，实测/理论 中位数 {float(np.median(ratio)):.2f}）")
    active = (mids > 0.0) | (starts > 0.0)
    if active.sum() >= 3:
        corr = float(np.corrcoef(m[active], g_mid[active])[0, 1])
        c.check(corr >= 0.9, f"{label}：轮胎层包络与滑移曲线的起落一致（相关系数 {corr:.3f}）")
    if m.max() > 1e-4:
        # 起叫/收叫时刻：音频包络与期望包络各自过"峰值的 20%/2%"的时刻应对上（滑移在阈值附近徘徊时，
        # 单看阈值穿越点没有意义——刚过线时增益还很小）
        on_audio = first_and_last(m > 0.2 * m.max())[0]
        on_expect = first_and_last(g_mid > 0.2 * g_mid.max())[0]
        off_audio = first_and_last(m > 0.02 * m.max())[1]
        off_expect = first_and_last(g_mid > 0.02 * g_mid.max())[1]
        # 采样各处的响度不匀（±50%），固定百分比的穿越点会挪动几块，所以容差按块给
        c.check(abs(on_audio - on_expect) <= 3 and -4 <= off_audio - off_expect <= 4,
                f"{label}：滑移过阈值 {thr:.2f} 后按增益曲线起叫（{on_expect * 10:.0f} ms，音频相差 {abs(on_audio - on_expect) * 10} ms），"
                f"回落后相差 {abs(off_audio - off_expect) * 10} ms")
        c.check(float(m.max()) >= 0.05, f"{label}：滑胎声可闻（轮胎层峰值块 RMS {float(m.max()):.3f}）")
    if index == 2:
        # 弯前重刹：8.6 s 前刹停、9.0 s 起松开刹车。以前轮速一低制动转矩就归零，车停不干净、
        # 以零点几 km/h 蠕行（状态行一直显示"车速 0.2"）
        c.check(d.speed[-1] == 0.0 and max(d.speed[-110:]) == 0.0,
                f"{label}：刹停后车速归零，松开刹车也停在原地（末尾车速 {d.speed[-1]:.3f} km/h）")
    return full, tire, d.rpm, base


def check_skid_threshold_shift(c):
    """同一工况换 preset：sporty 的起叫阈值 0.25（缺省 0.4）。方向用 6 秒缓慢打到底，
    轮胎缓缓接近附着极限，两种 preset 下滑胎声应在各自的阈值处起叫，且时刻对得上增益曲线的预言。"""
    def pedal(t):
        if t < 6.0:
            return (0.5, 0.0, 0.0, 0, True, False)  # 加速到约 58 km/h
        if t < 12.0:
            return (0.15, 0.0, 0.5 * (t - 6.0) / 6.0, 0, True, False)  # 收油，方向缓慢打到底
        return (0.0, 0.6, 0.0, 0, True, False)

    onset, gain_at_audio_onset = {}, []
    for preset_path in (None, scenes.SPORTY):
        d = Drive().run(13.0, pedal)
        base = model_preset(base_preset(preset_path))
        tire, _ = render(d.inputs, with_gains(base, engine_gain=0.0))
        m, g = block_rms(tire), tire_gain_curve(d.slip, base.skid_threshold)[1]
        full_scale = base.tire_gain * base.surface_gain[0] * SKID_RMS  # 该 preset 下满增益的响度
        # 起叫 = 包络达到满增益的 10%：两种 preset 用同一个绝对响度标准
        audio_on, expect_on = first_and_last(m > 0.1 * full_scale)[0], first_and_last(g > 0.1)[0]
        onset[preset_path.stem if preset_path else "default"] = (audio_on, expect_on)
        if audio_on is not None:
            gain_at_audio_onset.append(float(g[audio_on]))
    late, early = onset["default"][0], onset["sporty"][0]
    # 音频起叫时增益曲线的预言应在 5%~20%（目标 10%）：采样各处响度不匀（±50%），缓慢爬升时
    # 固定百分比的穿越点会挪动几块，按增益而不是按毫秒卡
    c.check(early is not None and late is not None and 5 <= late - early <= 150
            and len(gain_at_audio_onset) == 2 and all(0.05 <= g <= 0.2 for g in gain_at_audio_onset),
            f"preset 阈值生效：方向缓慢打到底时滑胎声起叫时刻 缺省(0.4) {late * 10:.0f} ms → "
            f"sporty(0.25) {early * 10:.0f} ms（提前 {(late - early) * 10} ms；音频起叫时增益曲线的预言 "
            + "、".join(f"{g:.2f}" for g in gain_at_audio_onset) + "）")


# ---- 路噪 ↔ 车速，起动机 ----

def road_noise_estimate(kmh, engine_gain):
    """按 gj26 的 Ground()（白噪声过两级 400 Hz 一阶低通，幅度 = 车速/300）推算路噪 RMS。
    engine_gain 是已经含 headroom 的有效增益。用来核对送进声音核心的车速确实是 km/h、
    熄火后确实只剩路噪。"""
    a = 1.0 - math.exp(-2.0 * math.pi * 400.0 / SR)
    r = 1.0 - a
    noise_rms = math.sqrt(a ** 4 * (1.0 + r * r) / (1.0 - r * r) ** 3) / math.sqrt(3.0)
    return 0.8 * math.tanh(1.2 * 0.9 * min(kmh / 300.0, 1.0) * noise_rms) * engine_gain


def check_road_noise(c):
    def pedal(t):
        if t < 1.0:
            return (0.0, 0.0, 0.0, 0, True, False)
        if t < 13.0:
            return (0.6, 0.0, 0.0, 0, True, False)  # 加速
        # 熄火滑行 1 s（引擎声消失），再轻刹（不会抱死）直到停，停住后踩着
        return (0.0, scenes.piecewise(t, [(14.0, 0.0), (15.0, 0.2)]), 0.0, 0, False, False)

    d = Drive().run(31.0, pedal)
    full, engine, tire, base = layers(c, "熄火滑行", d.inputs)
    rpm, speed = np.asarray(d.rpm), np.asarray(d.speed)
    tail = float(block_rms(full[-int(1.0 * SR):]).max())
    c.check(float(block_rms(tire).max()) < 1e-4 and tail < 1e-5 and speed[-1] == 0.0,
            f"熄火滑行不产生滑移：轮胎层无声；停稳后（引擎熄火）完全寂静（末 1 s 最大块 RMS {tail:.1e}）")
    win, hop = int(round(0.5 / BLOCK_S)), int(round(0.25 / BLOCK_S))
    rows = []
    for j in range(int(13.6 / BLOCK_S), len(rpm) - win, hop):
        v = float(np.mean(speed[j:j + win]))
        if v >= 20.0 and float(rpm[j:j + win].max()) < 30.0:
            rows.append((v, float(np.sqrt(np.mean(full[j * BLOCK:(j + win) * BLOCK].astype(np.float64) ** 2)))))
    ratio = np.array([rms / v for v, rms in rows])
    spread = float(ratio.max() / ratio.min())
    near60 = min(rows, key=lambda r: abs(r[0] - 60.0))
    expect = road_noise_estimate(near60[0], base.engine_gain)
    c.check(len(rows) >= 6 and spread < 1.5,
            f"路噪 ↔ 车速：熄火后路噪幅度与车速成正比（{len(rows)} 个窗，{rows[0][0]:.0f}→{rows[-1][0]:.0f} km/h，"
            f"RMS/车速 的最大最小比 {spread:.2f}）")
    c.check(0.67 < near60[1] / expect < 1.5,
            f"路噪 ↔ 车速：{near60[0]:.0f} km/h 时路噪 RMS {near60[1]:.5f}，按 gj26 推算 {expect:.5f}（{near60[1] / expect:.2f} 倍）")


def check_starter(c):
    def pedal(t):
        return (0.0, 0.0, 0.0, 0, t >= 2.0, 1.0 <= t < 2.0)

    d = Drive().run(4.5, pedal)
    _, engine, _, _ = layers(c, "起动", d.inputs)

    def spectrum(t0, t1):
        seg = engine[int(t0 * SR):int(t1 * SR)].astype(np.float64)
        spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), NFFT))
        freqs = np.fft.rfftfreq(NFFT, 1.0 / SR)
        at = lambda f: float(np.interp(f, freqs, spec))
        return at(STARTER_HZ), 0.5 * (at(STARTER_HZ - 20.0) + at(STARTER_HZ + 20.0))

    before = float(np.sqrt(np.mean(engine[int(0.2 * SR):int(0.9 * SR)].astype(np.float64) ** 2)))
    crank, crank_side = spectrum(1.4, 1.9)
    after, _ = spectrum(2.6, 3.6)
    rpm_crank = float(np.median(d.rpm[int(1.4 / BLOCK_S):int(1.9 / BLOCK_S)]))
    c.check(before < 1e-6, f"起动：没起动之前完全无声（RMS {before:.1e}）")
    c.check(200.0 <= rpm_crank <= 300.0,
            f"起动：起动机把发动机拖到 {rpm_crank:.0f} rpm（应在 250 左右；以前被怠速下限顶到 900）")
    c.check(crank > 4.0 * crank_side and crank > 10.0 * after,
            f"起动：起动机带动时有 {STARTER_HZ:.0f} Hz 啸叫，着火后消失"
            f"（啸叫/旁频 {crank / crank_side:.1f} 倍，着火后降至 {crank / after:.0f} 分之一）")


# ---- 长时间驾驶 ----

def random_driving(rng, sim):
    """随机驾驶脚本 fn(t) -> step 的关键字参数。每段 1.5~6 s：多数段落朝一个随机目标车速开
    （带反馈的油门/刹车，方向保持一个小角度），其余是大油门大方向甩尾、踩死刹车、烧胎画圆、
    手动挂倒挡；踏板按键盘的速率斜坡过去。偶尔切路面、熄火/再起动、手动换挡。"""
    rate = {"throttle": 0.55, "brake": 0.8, "steer": 1.4}
    cur = {k: 0.0 for k in rate}
    st = {"until": 0.0, "kind": "cruise", "target": 40.0, "steer": 0.0, "request": 0, "next_request": 0.0,
          "surface": 0, "running": True, "cranking": False, "auto_gearbox": True, "off_since": 0.0,
          "crank_until": None}
    kinds = ["cruise"] * 7 + ["slide", "burnout", "lockup", "reverse"]

    def clamp01(x):
        return min(max(x, 0.0), 1.0)

    def fn(t):
        if t >= st["until"]:
            st["kind"] = str(rng.choice(kinds))  # 巡航段长一些；激烈动作短一些
            st["until"] = t + float(rng.uniform(4.0, 10.0) if st["kind"] == "cruise" else rng.uniform(1.5, 4.0))
            st["target"] = float(rng.uniform(15.0, 110.0))
            st["steer"] = float(rng.choice([0.0, 0.0, 0.08, -0.08, 0.2, -0.2]))
            st["auto_gearbox"] = st["kind"] != "reverse"
            if rng.random() < 0.5:  # 换路面就一定换到别的路面；一半时间在沥青上，其余六种均分
                others = [i for i in range(len(SURFACES)) if i != st["surface"]]
                st["surface"] = 0 if rng.random() < 0.5 else int(rng.choice(others))
            if st["running"] and rng.random() < 0.01:
                st["running"], st["off_since"] = False, t
            if not st["auto_gearbox"] and rng.random() < 0.3:
                st["request"] = int(rng.choice([-1, 1]))
        if st["crank_until"] is not None and t >= st["crank_until"]:
            st["cranking"], st["running"], st["crank_until"] = False, True, None
        if not st["running"] and st["crank_until"] is None and t - st["off_since"] > 1.5 and rng.random() < 0.004:
            st["cranking"], st["crank_until"] = True, t + 0.6
        gear = sim.last.gear if sim.last is not None else 0
        speed = sim.last.speed_kmh if sim.last is not None else 0.0
        side = 1.0 if st["steer"] >= 0.0 else -1.0
        kind = st["kind"]
        if kind == "cruise":
            # 朝目标车速开：不够就加油（最多 0.6，打滑时像牵引力控制一样收油），超了轻刹；车在倒退就先刹停
            slip = sim.last.slip if sim.last is not None else 0.0
            # 方向随车速收敛：0.06（约 2°）在 75 km/h 就是 0.7 g 的弯，巡航时越快方向要越小
            cruise_steer = st["steer"] * min(1.0, 40.0 / max(speed, 10.0))
            # 1 挡油门超过约 0.55 在干地上也烧胎（320 N·m × 13.26 超过后轴附着），1 挡少给油
            cap = 0.35 if gear <= 1 else 0.6
            if speed < 0.0:
                want = {"throttle": 0.0, "brake": 0.5, "steer": cruise_steer}
            else:
                want = {"throttle": min(clamp01((0.25 + 0.08 * (st["target"] - speed)) * (0.3 if slip > 0.5 else 1.0)), cap),
                        "brake": clamp01(0.06 * (speed - st["target"] - 8.0)), "steer": cruise_steer}
        elif kind == "slide":    # 大油门 + 大方向：甩尾或推头
            want = {"throttle": 1.0, "brake": 0.0, "steer": 0.6 * side}
        elif kind == "lockup":   # 踩死刹车
            want = {"throttle": 0.0, "brake": 1.0, "steer": st["steer"]}
        elif kind == "burnout":  # 大油门 + 固定方向：起步烧胎 / 画圆
            want = {"throttle": 1.0, "brake": 0.0, "steer": 0.3 * side}
        else:                    # reverse：手动降到空挡再挂倒挡（停稳才允许），再倒着走
            want = {"throttle": 0.3 if gear == -1 else 0.0, "brake": 0.0 if gear == -1 else 1.0, "steer": st["steer"]}
            if gear > -1 and t >= st["next_request"]:
                st["request"], st["next_request"] = -1, t + 0.5
        for k, r in rate.items():
            cur[k] += min(max(want[k] - cur[k], -r * VEH_MODEL_DT), r * VEH_MODEL_DT)
        request, st["request"] = st["request"], 0  # gear_request 只在一步内有效
        return dict(throttle=cur["throttle"], brake=cur["brake"], steer=cur["steer"], gear_request=request,
                    surface=st["surface"], running=st["running"], cranking=st["cranking"],
                    auto_gearbox=st["auto_gearbox"])

    return fn


def check_long_drive(c, seeds=4, seconds=150.0):
    core = VehSoundCore(SOUND_DLL)
    base = model_preset(base_preset())
    assert core.set_preset(base) == 0
    core.set_skid_sample(SKID)
    cfg = model_config(base_preset())  # 与应用一致的组装
    buf = np.zeros(BLOCK, dtype=np.float32)
    rng = np.random.default_rng(20261216)
    bad_model, bad_audio, silent, blocks = [], [], 0, 0
    moving, sliding, gears, surfaces, peak = 0, 0, set(), set(), 0.0
    for _ in range(seeds):
        sim = ModelSim(cfg)
        ns = SimpleNamespace(cfg=sim.cfg, weight=sim.weight)
        fn = random_driving(rng, sim)
        for _ in range(int(round(seconds / BLOCK_S))):
            # run() 每次调用都从 t=0 计时，脚本要用模型的累计步数取绝对时间
            out = sim.run(BLOCK_S, lambda _, last: (
                bad_model.extend(violations(ns, last)) if last is not None else None) or fn(sim.steps * VEH_MODEL_DT))
            gears.add(out.gear)
            surfaces.add(sim.ped.surface)
            moving += out.speed_kmh > 30.0
            sliding += out.slip > 0.4
            if core.render_into(VehSoundInput(
                    rpm=out.rpm, throttle=sim.ped.throttle, speed=abs(out.speed_kmh), slip=out.slip, slip_angle=0.0,
                    surface=sim.ped.surface, grass=SURFACES[sim.ped.surface] in GRASS,
                    running=out.running, cranking=sim.ped.cranking and out.rpm < RPM_IDLE, stall=0.0), buf) != 0:
                bad_audio.append(f"{sim.steps * VEH_MODEL_DT:.2f}s 渲染错误")
            if not np.all(np.isfinite(buf)):
                bad_audio.append(f"{sim.steps * VEH_MODEL_DT:.2f}s NaN")
            peak = max(peak, float(np.max(np.abs(buf))))
            if peak >= 0.999:
                bad_audio.append(f"{sim.steps * VEH_MODEL_DT:.2f}s 削波 峰值 {peak:.3f}")
            silent += out.running and out.rpm > 500.0 and float(np.max(np.abs(buf))) == 0.0
            blocks += 1
    total = seeds * seconds
    c.check(not bad_model, f"长时间驾驶（{total:.0f} s 随机驾驶）：模型不变量全部成立"
            + ("" if not bad_model else f"；违反 {len(bad_model)} 步，例如 {bad_model[0]}"))
    c.check(not bad_audio, f"长时间驾驶：渲染错误 0、NaN 0、削波 0（{blocks} 块，全程峰值 {peak:.3f}）"
            + ("" if not bad_audio else f"；{len(bad_audio)} 处，例如 {bad_audio[0]}"))
    c.check(silent == 0, f"长时间驾驶：引擎运转时声音从不中断（无声块 {silent}）")
    c.check(moving > 0.35 * blocks and 0.02 * blocks < sliding < 0.45 * blocks and len(gears) >= 6 and len(surfaces) >= 5,
            f"长时间驾驶的覆盖面：{moving / blocks * 100:.0f}% 的时间车速 >30 km/h，{sliding / blocks * 100:.1f}% 在打滑，"
            f"挡位 {sorted(gears)}，路面 {len(surfaces)} 种")


def main():
    c = Checker("音频耦合")
    contrast_floor = estimator_selfcheck(c)
    check_pitch(c, contrast_floor)
    kept = {}
    for index in (1, 2, 3, 5):  # 烧胎起步、弯前重刹抱死、收油入弯推头、动力甩尾
        kept[index] = check_skid(c, index)
    check_engine_lines_under_skid(c, kept[1][0], kept[1][1], kept[1][2], kept[1][3].rpm_limit, "烧胎起步")
    check_skid_threshold_shift(c)
    check_road_noise(c)
    check_starter(c)
    check_long_drive(c)
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
