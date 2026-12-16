/* veh_model —— 完备车辆动力学模型（计划 vehicle_model，10 自由度，1 ms 定步长）
 *
 * 自由度：车身平面 3（vx, vy, 横摆角速度 r）+ 簧载垂向 3（heave/pitch/roll）
 *         + 四轮旋转 4（wx[4]）；另有发动机转速 we（动力链自由度）。
 * 约束：确定性（无随机量）、无堆分配、无锁、无文件 IO；同输入序列逐位可复现。
 * 输出经宿主组装成 veh_sound 的 VehSoundInput（slip = 四轮联合滑移利用率最大值）。
 *
 * 坐标约定：车体系 x 向前、y 向左、z 向上；横摆角速度 r 为正 = 左转；
 * pitch 为正 = 俯冲（点头），roll 为正 = 车身向右倾（左转时外侧受压）。
 * 轮序：0=左前 FL, 1=右前 FR, 2=左后 RL, 3=右后 RR。
 */
#ifndef VEH_MODEL_H
#define VEH_MODEL_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C"
{
#endif

#define VEH_MODEL_FORMAT_VERSION 1u
#define VEH_MODEL_DT 0.001f       /* 固定步长：1 ms */
#define VEH_MODEL_WHEELS 4
#define VEH_MODEL_SURFACES 7      /* 与 veh_sound 的 VehSurface 顺序一致 */
#define VEH_MODEL_GEAR_COUNT 5   /* 前进挡数；gear 取值 -1=R，0=N，1..5（gear_ratios[gear-1]） */

/* Windows 共享库导出：构建 DLL 的目标定义 VEH_MODEL_BUILD_SHARED */
#if defined(_WIN32) && defined(VEH_MODEL_BUILD_SHARED)
#define VEH_MODEL_API __declspec(dllexport)
#else
#define VEH_MODEL_API
#endif

typedef enum VehModelSurface
{
    VEH_MODEL_SURFACE_ASPHALT = 0,
    VEH_MODEL_SURFACE_ASPHALT_WET,
    VEH_MODEL_SURFACE_COBBLE,
    VEH_MODEL_SURFACE_ICE,
    VEH_MODEL_SURFACE_DIRT,
    VEH_MODEL_SURFACE_GRAVEL,
    VEH_MODEL_SURFACE_GRASS
} VehModelSurface;

typedef enum VehModelAxle
{
    VEH_MODEL_AXLE_FRONT = 0,
    VEH_MODEL_AXLE_REAR = 1
} VehModelAxle;

typedef struct VehModelConfig
{
    uint32_t format_version;

    /* 整车 */
    float mass_sprung;   /* 簧载质量 kg，>0 */
    float mass_unsprung; /* 每轮非簧载质量 kg，>=0 */
    float a;             /* 质心到前轴 m，>0 */
    float b;             /* 质心到后轴 m，>0 */
    float track_width;   /* 轮距 m，>0 */
    float cg_height;     /* 质心高 m，>0 */
    float wheel_radius;  /* 轮半径 m，>0 */
    float Iz;            /* 横摆惯量 kg·m²，>0 */
    float Iw;            /* 单轮旋转惯量 kg·m²，>0 */
    float Ixx_roll;      /* 簧载侧倾惯量 kg·m²，>0 */
    float Iyy_pitch;     /* 簧载俯仰惯量 kg·m²，>0 */

    /* 动力链 */
    float gear_ratios[VEH_MODEL_GEAR_COUNT]; /* 1..5 挡传动比，>0 */
    float reverse_ratio;                     /* 倒挡传动比，>0 */
    float final_drive;                       /* 主减速比，>0 */
    float Ie;                                /* 发动机旋转惯量 kg·m²，>0 */
    float clutch_capacity;                   /* 离合转矩容量 N·m，>0 */
    float max_torque;                        /* 发动机最大转矩 N·m，>0 */
    float idle_rpm;                          /* 怠速 rpm，>0 */
    float shift_up_rpm;                      /* 自动升挡阈值 */
    float shift_down_rpm;                    /* 自动降挡阈值 */
    float rpm_limit;                         /* 断油转速（模型钳位，声音核心另有断油声） */

    /* 轮胎（Pacejka 简化，滑移量按峰值归一） */
    float pacejka_b;
    float pacejka_c;
    float pacejka_e;        /* 曲线形状因子，有限数且在 [0, 1] 内 */
    float peak_slip_ratio;     /* 纵向滑移率峰值（约 0.1），(0, 1] */
    float peak_slip_angle_rad; /* 侧偏角峰值（弧度，约 0.14），(0, 0.6] */
    float mu_scale[VEH_MODEL_SURFACES]; /* 各路面附着缩放，(0, 2] */

    /* 悬架（四角 FL FR RL RR） */
    float k_spring[VEH_MODEL_WHEELS];  /* N/m */
    float c_damper[VEH_MODEL_WHEELS];  /* N·s/m */

    /* 制动（每轮最大制动力矩） */
    float brake_torque_front; /* N·m */
    float brake_torque_rear;  /* N·m */

    /* 转向 */
    float max_steer_deg; /* 前轮最大转角 deg，>0 */
    float steer_rate;    /* 转角速率 deg/s，>0 */

    /* 环境 */
    float cd_a;        /* 0.5ρCdA */
    float rolling_res; /* 滚阻系数（×总重） */
    float road_grade;  /* 坡度（sin 值，沿 x 正向上坡为正） */

    int driven_axle; /* VehModelAxle：驱动轴 */
} VehModelConfig;

typedef struct VehModelPedals
{
    float throttle; /* 0~1（宿主已钳位，核心再钳一次） */
    float brake;    /* 0~1 */
    float steer;    /* -1~1，正 = 左转 */
    int gear_request;  /* 手动换挡请求：+1 升挡 / -1 降挡 / 0 无。单步有效，模型消费后不回写，宿主发出后须自行清零。
                          互锁：车速 > 1 m/s 挂不进倒挡，< −1 m/s 挂不进前进挡 */
    bool auto_gearbox;  /* true = 自动挡：按轮端折算转速升降挡；发动机运转且踩油门即结合前进挡
                          （车还在以 ≤ 9 km/h 后退时也结合）；不提供倒挡 */
    int surface;        /* VehModelSurface */
    bool running;       /* 发动机运转 */
    bool cranking;      /* 起动机带动（没着火时发动机被拖到约 250 rpm） */
} VehModelPedals;

typedef struct VehModelOut
{
    float rpm;        /* 发动机转速；没着火且没被起动机拖动时为 0 */
    float speed_kmh;  /* 车速（vx×3.6，倒车为负） */
    float slip;       /* 联合滑移利用率 0~1：各轮归一滑移 σ=max(|κ|/κ峰, |tanα|/α峰) 的最大值；
                         ≥0.4 即处于附着极限，抱死/烧胎/侧滑 = 1.0。喂给声音核心 */
    float lateral_g;  /* 车身侧向加速度 / g */
    float yaw_rate;   /* 横摆角速度 rad/s（正 = 左转） */
    float wx[VEH_MODEL_WHEELS]; /* 各轮旋转角速度 rad/s（滑胎声调制用） */
    float fz[VEH_MODEL_WHEELS]; /* 各轮垂向载荷 N（调试与验证用） */
    int gear;         /* -1=R，0=N，1..VEH_MODEL_GEAR_COUNT */
    bool clutch_engaged;
    bool running;
} VehModelOut;

/* 状态由宿主按字节数分配；所有访问走函数。0 成功，<0 参数非法。
 * veh_model_init 校验 config：非法时返回 <0，且不改动状态缓冲里已有的内容。
 * veh_model_step 推进一个 VEH_MODEL_DT；未经成功 init 的状态返回 -1，不推进。 */
VEH_MODEL_API int veh_model_state_bytes(void);
VEH_MODEL_API int veh_model_init(void *state, const VehModelConfig *cfg);
VEH_MODEL_API int veh_model_set_pedals(void *state, const VehModelPedals *pedals);
VEH_MODEL_API int veh_model_step(void *state);
VEH_MODEL_API void veh_model_out(const void *state, VehModelOut *out);
VEH_MODEL_API int veh_model_last_fault(void *state);

#ifdef __cplusplus
}
#endif

#endif /* VEH_MODEL_H */
