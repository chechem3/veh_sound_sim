/* veh_tire —— 滑胎采样循环播放层（内部模块，供 veh_synth.c 调用）
 * 增益按归一化滑移量：起叫阈值以下为 0，以上线性到 1（阈值默认 0.4，参照 VDrift 的 -0.4 偏移）。
 * 循环点做交叉淡化避免接缝咔哒；音高模式 1 = 随增益反向（VDrift 的 pitch = 1 - k*gain）。
 */
#ifndef VEH_TIRE_H
#define VEH_TIRE_H

#include "car_synth.h"

#ifdef __cplusplus
extern "C"
{
#endif

typedef struct VehTire
{
    const float *samples; /* 宿主持有的单声道 44100 Hz 循环采样 */
    int count;
    float position;    /* 采样位置（浮点，支持变音高） */
    float gain_smooth; /* 平滑后的增益 */
    float threshold;
    int pitch_mode;
} VehTire;

void veh_tire_init(VehTire *tire);
void veh_tire_set_sample(VehTire *tire, const float *samples, int count);
void veh_tire_set_threshold(VehTire *tire, float threshold);
void veh_tire_set_pitch_mode(VehTire *tire, int mode);
/* 渲染滑胎层；slip 为 0~1 归一化滑移量，gain_scale 为本路面系数；输出与 out 相加 */
void veh_tire_render(VehTire *tire, float slip, float gain_scale, float *out, int frames);

#ifdef __cplusplus
}
#endif

#endif /* VEH_TIRE_H */
