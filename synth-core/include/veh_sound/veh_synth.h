/* veh_synth —— 可移植 C 车辆声音合成核心（计划 vehicle_sound_sim）
 *
 * 分层：
 *   - third_party/gj26（公有领域）：引擎、起动机、地面噪声、滑移擦地噪声
 *   - 本核心：输入钳位与故障位、preset、滑胎采样层（veh_tire.h）、混音限幅
 * 约束：任何入口都不做堆分配、不上锁、不读文件，可进音频回调（AC6）。
 */
#ifndef VEH_SOUND_H
#define VEH_SOUND_H

#include "car_synth.h"

#ifdef __cplusplus
extern "C"
{
#endif

#define VEH_SOUND_FORMAT_VERSION 1u
#define VEH_SOUND_SAMPLE_RATE CAR_SYNTH_SAMPLE_RATE

/* Windows 共享库导出：构建 DLL 的目标定义 VEH_SOUND_BUILD_SHARED */
#if defined(_WIN32) && defined(VEH_SOUND_BUILD_SHARED)
#define VEH_SOUND_API __declspec(dllexport)
#else
#define VEH_SOUND_API
#endif

/* 路面类型；滑胎增益系数由 preset 的 surface_gain[] 给出 */
typedef enum VehSurface
{
    VEH_SURFACE_ASPHALT = 0,
    VEH_SURFACE_ASPHALT_WET,
    VEH_SURFACE_COBBLE,
    VEH_SURFACE_ICE,
    VEH_SURFACE_DIRT,
    VEH_SURFACE_GRAVEL,
    VEH_SURFACE_GRASS,
    VEH_SURFACE_COUNT
} VehSurface;

typedef struct VehSoundInput
{
    float rpm;      /* 发动机转速，rpm；无效值由核心钳位 */
    float throttle; /* 0~1 */
    float speed;    /* 车速，km/h，供 gj26 的地面噪声 */
    float slip;     /* 0~1 归一化滑移量（起叫阈值见 preset） */
    float slip_angle; /* 预留，当前未使用，填 0 */
    int surface;    /* VehSurface */
    bool grass;     /* 松软路面标志，供 gj26 地面噪声切换音色 */
    bool running;   /* 发动机是否在运转 */
    bool cranking;  /* 起动机是否在带动 */
    float stall;    /* 0~1，熄火抖动 */
} VehSoundInput;

typedef struct VehSoundPreset
{
    uint32_t format_version; /* 必须为 VEH_SOUND_FORMAT_VERSION */
    float rpm_limit;         /* 输入钳位上限；gj26 内置断油固定在编译期 CAR_SYNTH_RPM_LIMIT */
    float engine_gain;       /* 引擎层增益，0~2 */
    float tire_gain;         /* 滑胎层增益，0~2 */
    float skid_threshold;    /* 起叫阈值，0~1（默认 0.4，参照 VDrift） */
    int skid_pitch_mode;     /* 0 = 音高固定；1 = 音高随增益反向（VDrift 风格） */
    float surface_gain[VEH_SURFACE_COUNT]; /* 每路面滑胎增益系数，参照 BeamNG 的每路面音量比 */
} VehSoundPreset;

/* 状态由宿主分配（核心内无堆分配），只通过下列函数访问 */
VEH_SOUND_API int veh_synth_state_bytes(void);
VEH_SOUND_API int veh_synth_init(void *state); /* 0 成功 */
/* 0 成功；<0 表示 preset 无效（版本不符或参数越界），状态保持可用 */
VEH_SOUND_API int veh_synth_set_preset(void *state, const VehSoundPreset *preset);
/* 采样由宿主持有并保证存活；count < 2 时视为取消滑胎层 */
VEH_SOUND_API void veh_synth_set_skid_sample(void *state, const float *samples, int count);
/* 0 成功；<0 表示输入无效（NaN/越界）：沿用上一次有效输入继续渲染并置故障位 */
VEH_SOUND_API int veh_synth_render(void *state, const VehSoundInput *input, float *out, int frames);
/* 最近一次 render 的输入故障位：0 正常，1 已钳位 */
VEH_SOUND_API int veh_synth_last_fault(void *state);

#ifdef __cplusplus
}
#endif

#endif /* VEH_SOUND_H */
