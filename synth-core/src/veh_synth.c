#include "veh_sound/veh_synth.h"
#include "veh_sound/veh_tire.h"

#include <math.h>
#include <string.h>

/* 每路面滑胎增益系数的缺省值。绝对值出自 BeamNG 的每路面音量比（研究证据 21：
 * 沥青 0.015、湿沥青/鹅卵石/冰面 0.025、泥土 0.030），这里换算成相对沥青的倍数；
 * 碎石/草皮按同类松软/湿滑路面插值。 */
static const float kDefaultSurfaceGain[VEH_SURFACE_COUNT] = {
    1.00f, /* asphalt */
    1.67f, /* asphalt_wet */
    1.67f, /* cobble */
    1.67f, /* ice */
    2.00f, /* dirt */
    1.60f, /* gravel */
    1.60f, /* grass */
};

/* gj26 的擦地噪声用 m/s 作 slip 单位（SLIDE_START 8 / SLIDE_FULL 60）。
 * 我们把 0~1 的归一化滑移映射为 0~120 m/s：归一化 0.5 时擦地噪声正好拉满。 */
#define SLIP_TO_MS 120.0f

typedef struct VehSoundState
{
    CarSynth synth;        /* vendored gj26：引擎/起动机/地面/擦地 */
    VehTire tire;          /* 滑胎采样层 */
    VehSoundPreset preset; /* 当前 preset（宿主可热切换） */
    VehSoundInput last;    /* 最近一次有效输入（输入故障时沿用） */
    int fault;             /* 输入故障位 */
} VehSoundState;

int veh_synth_state_bytes(void)
{
    return (int)sizeof(VehSoundState);
}

static int PresetValid(const VehSoundPreset *p)
{
    if (p == NULL || p->format_version != VEH_SOUND_FORMAT_VERSION)
    {
        return 0;
    }
    if (!isfinite(p->rpm_limit) || p->rpm_limit < 500.0f || p->rpm_limit > 20000.0f)
    {
        return 0;
    }
    if (!isfinite(p->engine_gain) || p->engine_gain < 0.0f || p->engine_gain > 2.0f)
    {
        return 0;
    }
    if (!isfinite(p->tire_gain) || p->tire_gain < 0.0f || p->tire_gain > 2.0f)
    {
        return 0;
    }
    if (!isfinite(p->skid_threshold) || p->skid_threshold < 0.0f || p->skid_threshold > 0.99f)
    {
        return 0;
    }
    if (p->skid_pitch_mode != 0 && p->skid_pitch_mode != 1)
    {
        return 0;
    }
    for (int i = 0; i < VEH_SURFACE_COUNT; ++i)
    {
        if (!isfinite(p->surface_gain[i]) || p->surface_gain[i] < 0.0f || p->surface_gain[i] > 4.0f)
        {
            return 0;
        }
    }
    return 1;
}

static void ApplyPreset(VehSoundState *s, const VehSoundPreset *p)
{
    s->preset = *p;
    veh_tire_set_threshold(&s->tire, p->skid_threshold);
    veh_tire_set_pitch_mode(&s->tire, p->skid_pitch_mode);
}

static void DefaultPreset(VehSoundPreset *p)
{
    p->format_version = VEH_SOUND_FORMAT_VERSION;
    p->rpm_limit = 8000.0f;
    p->engine_gain = 1.0f;
    p->tire_gain = 1.0f;
    p->skid_threshold = 0.4f;
    p->skid_pitch_mode = 0;
    for (int i = 0; i < VEH_SURFACE_COUNT; ++i)
    {
        p->surface_gain[i] = kDefaultSurfaceGain[i];
    }
}

int veh_synth_init(void *state)
{
    VehSoundState *s = (VehSoundState *)state;
    if (s == NULL)
    {
        return -1;
    }
    memset(s, 0, sizeof(*s));
    CarSynthInit(&s->synth);
    veh_tire_init(&s->tire);
    DefaultPreset(&s->preset);
    ApplyPreset(s, &s->preset);
    s->last.rpm = 0.0f;
    s->last.throttle = 0.0f;
    s->last.speed = 0.0f;
    s->last.slip = 0.0f;
    s->last.surface = VEH_SURFACE_ASPHALT;
    s->last.grass = false;
    s->last.running = false;
    s->last.cranking = false;
    s->last.stall = 0.0f;
    s->last.slip_angle = 0.0f;
    s->fault = 0;
    return 0;
}

int veh_synth_set_preset(void *state, const VehSoundPreset *preset)
{
    VehSoundState *s = (VehSoundState *)state;
    if (s == NULL || !PresetValid(preset))
    {
        return -1;
    }
    ApplyPreset(s, preset);
    return 0;
}

void veh_synth_set_skid_sample(void *state, const float *samples, int count)
{
    VehSoundState *s = (VehSoundState *)state;
    if (s == NULL)
    {
        return;
    }
    veh_tire_set_sample(&s->tire, samples, count);
}

int veh_synth_last_fault(void *state)
{
    VehSoundState *s = (VehSoundState *)state;
    return (s != NULL) ? s->fault : 1;
}

/* 输入有效性检查：任何 float 通道 NaN/Inf 或明显越界都算无效 */
static int InputValid(const VehSoundInput *in)
{
    if (!isfinite(in->rpm) || in->rpm < 0.0f || in->rpm > 30000.0f)
    {
        return 0;
    }
    if (!isfinite(in->throttle) || in->throttle < 0.0f || in->throttle > 1.0f)
    {
        return 0;
    }
    if (!isfinite(in->speed) || in->speed < 0.0f || in->speed > 1000.0f)
    {
        return 0;
    }
    if (!isfinite(in->slip) || in->slip < 0.0f || in->slip > 1.0f)
    {
        return 0;
    }
    if (!isfinite(in->stall) || in->stall < 0.0f || in->stall > 1.0f)
    {
        return 0;
    }
    if (!isfinite(in->slip_angle))
    {
        return 0;
    }
    if (in->surface < 0 || in->surface >= VEH_SURFACE_COUNT)
    {
        return 0;
    }
    return 1;
}

int veh_synth_render(void *state, const VehSoundInput *input, float *out, int frames)
{
    VehSoundState *s = (VehSoundState *)state;
    if (s == NULL || out == NULL || frames <= 0)
    {
        return -1;
    }

    const VehSoundInput *use = input;
    int rc = 0;
    if (!InputValid(input))
    {
        /* 无效输入：沿用上次有效值继续渲染，置故障位并返回负错误码（输出不中断、无 NaN） */
        s->fault = 1;
        use = &s->last;
        rc = -2;
    }
    else
    {
        s->fault = 0;
        s->last = *input;
    }

    CarSynthInput gin;
    gin.rpm = fminf(use->rpm, s->preset.rpm_limit);
    gin.throttle = use->throttle;
    gin.speed = use->speed;
    gin.slip = use->slip * SLIP_TO_MS; /* 只驱动 gj26 的擦地噪声；啸叫口留空 */
    gin.grass = use->grass;
    gin.stall = use->stall;
    gin.running = use->running;
    gin.cranking = use->cranking;

    float gain_scale = s->preset.tire_gain * s->preset.surface_gain[use->surface];

    for (int i = 0; i < frames; i++)
    {
        float raw = 0.0f;
        CarSynthRender(&s->synth, &gin, &raw, 1);
        float mixed = s->preset.engine_gain * raw;
        veh_tire_render(&s->tire, use->slip, gain_scale, &mixed, 1);
        out[i] = fminf(fmaxf(mixed, -1.0f), 1.0f);
    }
    return rc;
}
