#include "veh_sound/veh_tire.h"

#include <math.h>

#define TIRE_SMOOTH_HZ 30.0f /* 增益平滑时间常数的截止频率 */

void veh_tire_init(VehTire *tire)
{
    tire->samples = NULL;
    tire->count = 0;
    tire->position = 0.0f;
    tire->gain_smooth = 0.0f;
    tire->threshold = 0.4f;
    tire->pitch_mode = 0;
}

void veh_tire_set_sample(VehTire *tire, const float *samples, int count)
{
    if (samples == NULL || count < 2)
    {
        tire->samples = NULL;
        tire->count = 0;
        tire->position = 0.0f;
        return;
    }
    tire->samples = samples;
    tire->count = count;
    tire->position = 0.0f;
}

void veh_tire_set_threshold(VehTire *tire, float threshold)
{
    if (isfinite(threshold))
    {
        tire->threshold = fminf(fmaxf(threshold, 0.0f), 0.99f);
    }
}

void veh_tire_set_pitch_mode(VehTire *tire, int mode)
{
    tire->pitch_mode = (mode == 1) ? 1 : 0;
}

/* 读一个循环采样点（线性插值；position 必须已在 [0, count) 内）。
 * 循环接缝由采样素材本身保证可循环（选样时挑可循环的 loop），核心不做交叉淡化。 */
static float TireRead(const VehTire *tire, float position)
{
    int i0 = (int)position;
    float part = position - (float)i0;
    int i1 = (i0 + 1) % tire->count;
    float a = tire->samples[i0];
    float b = tire->samples[i1];
    return a + (b - a) * part;
}

void veh_tire_render(VehTire *tire, float slip, float gain_scale, float *out, int frames)
{
    float target = 0.0f;
    if (tire->samples != NULL && isfinite(slip) && gain_scale > 0.0f)
    {
        float s = fminf(fmaxf(slip, 0.0f), 1.0f);
        float span = 1.0f - tire->threshold;
        if (span > 0.001f)
        {
            target = fminf(fmaxf((s - tire->threshold) / span, 0.0f), 1.0f);
        }
    }
    /* 一阶平滑，避免增益跳变产生咔哒 */
    tire->gain_smooth += (target - tire->gain_smooth) * (1.0f - expf(-6.2831853f * TIRE_SMOOTH_HZ / (float)CAR_SYNTH_SAMPLE_RATE));

    if (tire->samples == NULL)
    {
        return;
    }

    float gain = tire->gain_smooth * gain_scale;
    if (gain <= 0.00001f)
    {
        /* 无声时位置保持，重新起叫不跳变 */
        return;
    }
    float rate = 1.0f;
    if (tire->pitch_mode == 1)
    {
        rate = 1.0f - 0.25f * tire->gain_smooth; /* VDrift：滑得越狠音调越低 */
    }
    float count_f = (float)tire->count;
    for (int i = 0; i < frames; i++)
    {
        out[i] += TireRead(tire, tire->position) * gain;
        tire->position += rate;
        if (tire->position >= count_f)
        {
            tire->position -= count_f;
        }
    }
}
