#include "veh_model/veh_model.h"
#include "veh_model/veh_tire_mf.h"

#include <math.h>
#include <string.h>

#define TWO_PI 6.2831853f
#define RPM_TO_RAD 0.1047197551f
#define GRAV 9.81f
#define LOW_SPEED_REF 2.0f
#define STALL_FRACTION 0.45f /* 变矩器失速转速 = 怠速 + 0.45×(升挡点−怠速) */
#define ENGINE_BRAKE_FRACTION 0.18f /* 关油门拖滞转矩 = 0.18×最大转矩×(转速/红线) */
#define CRANK_RPM 250.0f    /* 起动机拖着发动机转的转速 */
#define AUTO_ENGAGE_ROLLBACK_MS 2.5f /* 自动挡结合前进挡时允许的最大后退车速（m/s） */
#define WHEEL_HELD_WX 0.5f  /* 轮速低于此值（rad/s）视为"接近不转"，制动按静摩擦处理 */
#define FZ_MIN 30.0f         /* 单轮簧载载荷下限（空载轮），保证数值非负 */

typedef struct VehModelState
{
    VehModelConfig cfg;
    VehModelPedals ped;
    float vx, vy, r, yaw, pos_x, pos_y;
    float heave, heave_v, pitch, pitch_v, roll, roll_v;
    float wx[VEH_MODEL_WHEELS];
    float we;
    int gear;
    float clutch_eng;
    float clutch_timer;
    float steer_deg;
    float kappa_f[VEH_MODEL_WHEELS];
    float alpha_f[VEH_MODEL_WHEELS];
    float ax_s, ay_s;
    float slip_out;
    float lateral_g;
    float fz_out[VEH_MODEL_WHEELS];
    int fault;
    int inited; /* 仅由成功的 veh_model_init 置 1；为 0 时 step 拒绝推进 */
} VehModelState;

static float Clamp(float v, float lo, float hi)
{
    return fminf(fmaxf(v, lo), hi);
}

static float Clamp01(float v)
{
    return Clamp(v, 0.0f, 1.0f);
}

static int ConfigValid(const VehModelConfig *c)
{
    if (c == NULL || c->format_version != VEH_MODEL_FORMAT_VERSION)
        return 0;
    const float pos_fields[] = {c->mass_sprung, c->a, c->b, c->track_width, c->cg_height,
                                c->wheel_radius, c->Iz, c->Iw, c->Ixx_roll, c->Iyy_pitch,
                                c->reverse_ratio, c->final_drive, c->Ie, c->clutch_capacity,
                                c->max_torque, c->idle_rpm, c->shift_down_rpm, c->shift_up_rpm,
                                c->rpm_limit, c->pacejka_b, c->pacejka_c, c->max_steer_deg,
                                c->steer_rate, c->cd_a};
    for (int i = 0; i < (int)(sizeof(pos_fields) / sizeof(pos_fields[0])); ++i)
    {
        if (!isfinite(pos_fields[i]) || pos_fields[i] <= 0.0f)
            return 0;
    }
    /* 魔术公式形状因子 E：NaN 会让轮胎力变 NaN（车悄悄"死"掉且不报故障），超出 [0,1] 曲线形状没有意义 */
    if (!isfinite(c->pacejka_e) || c->pacejka_e < 0.0f || c->pacejka_e > 1.0f)
        return 0;
    if (!isfinite(c->mass_unsprung) || c->mass_unsprung < 0.0f)
        return 0;
    for (int g = 0; g < VEH_MODEL_GEAR_COUNT; ++g)
    {
        if (!isfinite(c->gear_ratios[g]) || c->gear_ratios[g] <= 0.0f)
            return 0;
    }
    for (int s = 0; s < VEH_MODEL_SURFACES; ++s)
    {
        if (!isfinite(c->mu_scale[s]) || c->mu_scale[s] <= 0.0f || c->mu_scale[s] > 2.0f)
            return 0;
    }
    for (int w = 0; w < VEH_MODEL_WHEELS; ++w)
    {
        if (!isfinite(c->k_spring[w]) || c->k_spring[w] <= 0.0f)
            return 0;
        if (!isfinite(c->c_damper[w]) || c->c_damper[w] < 0.0f)
            return 0;
    }
    if (!isfinite(c->peak_slip_ratio) || c->peak_slip_ratio <= 0.0f || c->peak_slip_ratio > 1.0f)
        return 0;
    if (!isfinite(c->peak_slip_angle_rad) || c->peak_slip_angle_rad <= 0.0f || c->peak_slip_angle_rad > 0.6f)
        return 0;
    if (!isfinite(c->brake_torque_front) || !isfinite(c->brake_torque_rear) ||
        c->brake_torque_front < 0.0f || c->brake_torque_rear < 0.0f)
        return 0;
    if (!isfinite(c->rolling_res) || c->rolling_res < 0.0f || c->rolling_res > 0.2f)
        return 0;
    if (!isfinite(c->road_grade) || fabsf(c->road_grade) > 0.6f)
        return 0;
    if (c->shift_down_rpm >= c->shift_up_rpm || c->idle_rpm >= c->shift_down_rpm)
        return 0;
    if (c->driven_axle != VEH_MODEL_AXLE_FRONT && c->driven_axle != VEH_MODEL_AXLE_REAR)
        return 0;
    if (c->rpm_limit < c->shift_up_rpm)
        return 0;
    return 1;
}

int veh_model_state_bytes(void)
{
    return (int)sizeof(VehModelState);
}

int veh_model_init(void *state, const VehModelConfig *cfg)
{
    VehModelState *s = (VehModelState *)state;
    if (s == NULL || !ConfigValid(cfg))
    {
        return -1;
    }
    memset(s, 0, sizeof(*s));
    s->cfg = *cfg;
    s->inited = 1;
    s->gear = 0;
    s->ped.surface = VEH_MODEL_SURFACE_ASPHALT;
    return 0;
}

static void Sanitize(float *v)
{
    if (!isfinite(*v))
    {
        *v = 0.0f;
    }
}

int veh_model_set_pedals(void *state, const VehModelPedals *pedals)
{
    VehModelState *s = (VehModelState *)state;
    if (s == NULL || pedals == NULL)
    {
        return -1;
    }
    s->ped.throttle = Clamp01(isfinite(pedals->throttle) ? pedals->throttle : 0.0f);
    s->ped.brake = Clamp01(isfinite(pedals->brake) ? pedals->brake : 0.0f);
    s->ped.steer = Clamp(isfinite(pedals->steer) ? pedals->steer : 0.0f, -1.0f, 1.0f);
    s->ped.gear_request = (pedals->gear_request > 0) ? 1 : (pedals->gear_request < 0 ? -1 : 0);
    s->ped.auto_gearbox = pedals->auto_gearbox;
    s->ped.surface = pedals->surface < 0 ? 0
                     : (pedals->surface > VEH_MODEL_SURFACES - 1 ? VEH_MODEL_SURFACES - 1
                                                                 : pedals->surface);
    s->ped.running = pedals->running;
    s->ped.cranking = pedals->cranking;
    return 0;
}

int veh_model_last_fault(void *state)
{
    VehModelState *s = (VehModelState *)state;
    return (s != NULL) ? s->fault : 1;
}

void veh_model_out(const void *state, VehModelOut *out)
{
    const VehModelState *s = (const VehModelState *)state;
    if (s == NULL || out == NULL)
    {
        return;
    }
    out->rpm = s->we / RPM_TO_RAD;
    out->speed_kmh = s->vx * 3.6f;
    out->gear = s->gear;
    out->clutch_engaged = s->clutch_eng > 0.5f;
    out->running = s->ped.running && s->we / RPM_TO_RAD > s->cfg.idle_rpm * 0.5f;
    out->lateral_g = s->lateral_g;
    out->yaw_rate = s->r;
    out->slip = s->slip_out;
    for (int i = 0; i < VEH_MODEL_WHEELS; ++i)
    {
        out->wx[i] = s->wx[i];
        out->fz[i] = s->fz_out[i];
    }
}

int veh_model_step(void *state)
{
    VehModelState *s = (VehModelState *)state;
    if (s == NULL || !s->inited)
    {
        return -1;
    }
    const VehModelConfig *c = &s->cfg;
    const float dt = VEH_MODEL_DT;
    const float m_total = c->mass_sprung + 4.0f * c->mass_unsprung;
    const float half = c->track_width * 0.5f;

    /* 转向 */
    float steer_target = s->ped.steer * c->max_steer_deg;
    float dsteer = Clamp(steer_target - s->steer_deg, -c->steer_rate * dt, c->steer_rate * dt);
    s->steer_deg += dsteer;
    float delta[VEH_MODEL_WHEELS] = {0.0f, 0.0f, 0.0f, 0.0f};
    delta[0] = s->steer_deg * (TWO_PI / 360.0f);
    delta[1] = delta[0];

    /* 动力链：换挡 + 离合 */
    int driven[2] = {2, 3};
    if (c->driven_axle == VEH_MODEL_AXLE_FRONT)
    {
        driven[0] = 0;
        driven[1] = 1;
    }
    float ratio = 0.0f, gb_dir = 1.0f;
    if (s->gear == -1)
    {
        ratio = c->reverse_ratio;
        gb_dir = -1.0f;
    }
    else if (s->gear >= 1)
    {
        ratio = c->gear_ratios[s->gear - 1];
    }

    float clutch_target = 0.0f;
    if (s->clutch_timer > 0.0f)
    {
        s->clutch_timer -= dt;
    }
    else if (s->ped.running && s->gear != 0)
    {
        clutch_target = 1.0f;
    }
    s->clutch_eng += (clutch_target - s->clutch_eng) * (1.0f - expf(-dt / 0.05f));

    /* 发动机转速（变矩器语义）：挂挡时 = 轮速折算转速，下限为失速转速（低速/打滑时泵轮带着
     * 油门空转），上限为红线；咬地后完全跟随轮速，换挡切断扭矩时同样跟随新挡位轮速
     * （自动挡换挡转速是下掉而不是轰上去）。空挡时油门自由转速。 */
    float mean_omega = (s->wx[driven[0]] + s->wx[driven[1]]) * 0.5f;
    float wheel_derived_rpm = fabsf(mean_omega) * (60.0f / TWO_PI) * ratio * c->final_drive;
    /* 变矩器失速转速：挂挡时发动机转速的下限，也是拖滞力矩归零的上界 */
    const float stall_rpm = c->idle_rpm + STALL_FRACTION * (c->shift_up_rpm - c->idle_rpm);
    float rpm_target;
    if (s->gear != 0)
    {
        float stall_floor = c->idle_rpm + s->ped.throttle * (stall_rpm - c->idle_rpm);
        rpm_target = Clamp(wheel_derived_rpm, stall_floor, c->rpm_limit);
    }
    else
    {
        rpm_target = c->idle_rpm + s->ped.throttle * (c->rpm_limit - c->idle_rpm);
    }
    if (!s->ped.running)
    {
        /* 没着火：起动机拖动时是起动转速，否则停转。（以前写成 max(上式, 250)，而上式的下限就是怠速，
         * 起动机于是把发动机拖到怠速转速，起动声听起来是怠速而不是低沉的起动） */
        rpm_target = s->ped.cranking ? CRANK_RPM : 0.0f;
    }
    /* rpm_target 单位是 RPM，we 是 rad/s，必须先换算再滤波；咬合后发动机与轮子机械锁定，滞后很小 */
    s->we += (rpm_target * RPM_TO_RAD - s->we) * (1.0f - expf(-dt / 0.06f));
    s->we = Clamp(s->we, 0.0f, c->rpm_limit * RPM_TO_RAD);

    /* 自动换挡。只有 1 挡在打滑时暂缓升挡：烧胎起步时输出轴转速虚高，不抑制会 1-2 挡来回跳；
     * 2 挡以上照常按输出轴转速换挡（升挡后输出轴转速按齿比落回升挡点以下，不会级联），
     * 否则持续全油门时 2 挡轮胎打滑会让发动机一直顶在红线 */
    float rpm_now = s->we / RPM_TO_RAD;
    if (s->ped.auto_gearbox && s->clutch_timer <= 0.0f)
    {
        if (s->gear == -1)
        {
            /* 自动模式不提供倒挡：从手动的 R 切回自动时先回空挡，否则卡在 R 上出不来。
             * 带一个换挡计时：刚离开 R 时发动机转速还在回落，高于"怠速+400"会被误判成要挂挡 */
            s->gear = 0;
            s->clutch_timer = 0.12f;
        }
        else if (s->gear == 0 && s->ped.running && s->vx >= -AUTO_ENGAGE_ROLLBACK_MS
                 && (s->ped.throttle > 0.05f || rpm_now > c->idle_rpm + 400.0f))
        {
            /* 自动挡踩油门就结合前进挡。倒车后车还在缓慢后退（≤ 9 km/h）时也要结合：
             * 空挡里只有滚动阻力，要十几秒才慢得到手动的互锁线（1 m/s），
             * 这期间发动机空轰、车还在后退 */
            s->gear = 1;
            s->clutch_timer = 0.10f;
        }
        else if (s->clutch_eng > 0.5f)
        {
            /* 升降挡看轮端折算转速（= 变速箱输出轴转速），不看发动机转速 */
            if (s->gear >= 1 && wheel_derived_rpm >= c->shift_up_rpm && s->gear < VEH_MODEL_GEAR_COUNT
                && (s->gear > 1 || s->slip_out < 0.3f))
            {
                s->gear += 1;
                s->clutch_timer = 0.5f;
            }
            else if (s->gear > 1 && wheel_derived_rpm <= c->shift_down_rpm)
            {
                s->gear -= 1;
                s->clutch_timer = 0.5f;
            }
        }
    }
    else if (!s->ped.auto_gearbox && s->ped.gear_request != 0 && s->clutch_timer <= 0.0f)
    {
        int next = s->gear + s->ped.gear_request;
        next = next < -1 ? -1 : (next > VEH_MODEL_GEAR_COUNT ? VEH_MODEL_GEAR_COUNT : next);
        /* 换挡互锁：还在往前走就挂不进倒挡，还在倒退就挂不进前进挡（空挡随时可挂） */
        int allowed = (next == -1) ? (s->vx <= 1.0f) : ((next >= 1) ? (s->vx >= -1.0f) : 1);
        if (next != s->gear && allowed)
        {
            s->gear = next;
            s->clutch_timer = 0.12f;
        }
    }
    s->ped.gear_request = 0;

    /* 垂向载荷：静态分配 + 准静态载荷转移。d_long/d_lat 都是全车总转移量，分到前/后（左/右）
     * 两个接地点各一半。每个轴上转移量守恒——外侧只接收内侧让出的载荷（内侧最多卸到空载）；
     * 否则内侧被钳在下限的同时外侧凭空增载，侧向加速度会突破 μ·g */
    float fz[VEH_MODEL_WHEELS];
    float static_front = c->mass_sprung * GRAV * (c->b / (c->a + c->b)) * 0.5f;
    float static_rear = c->mass_sprung * GRAV * (c->a / (c->a + c->b)) * 0.5f;
    float d_long = -m_total * s->ax_s * c->cg_height / (c->a + c->b);
    float d_lat = -m_total * s->ay_s * c->cg_height / c->track_width;
    float f_uns = c->mass_unsprung * GRAV;
    d_long = Clamp(d_long, -(static_front - FZ_MIN) * 2.0f, (static_rear - FZ_MIN) * 2.0f);
    float axle[2] = {static_front + d_long * 0.5f, static_rear - d_long * 0.5f};
    for (int i = 0; i < VEH_MODEL_WHEELS; ++i)
    {
        /* 横向转移前后轴各担一半（前后悬架侧倾刚度相同） */
        float avail = axle[i < 2 ? 0 : 1] - FZ_MIN;
        float d_pair = Clamp(d_lat * 0.5f, -avail, avail);
        fz[i] = axle[i < 2 ? 0 : 1] + ((i == 0 || i == 2) ? d_pair : -d_pair) + f_uns;
        s->fz_out[i] = fz[i];
    }

    /* 各轮滑移与轮胎力 */
    float fx_w[VEH_MODEL_WHEELS], fy_w[VEH_MODEL_WHEELS];
    const float mu = c->mu_scale[s->ped.surface];
    const float x_arm[VEH_MODEL_WHEELS] = {c->a, c->a, -c->b, -c->b};
    const float y_arm[VEH_MODEL_WHEELS] = {half, -half, half, -half};
    const float tire_relax = 1.0f - expf(-dt / 0.02f);
    float slip_util = 0.0f;
    for (int i = 0; i < VEH_MODEL_WHEELS; ++i)
    {
        /* 轮心速度转到车轮坐标系，纵向滑移率与侧偏角按轮平面的速度分量算。
         * 车身系近似式 v_lat/v_long − tanδ 在原地和低速时退化成 −tanδ，停车打方向会凭空产生侧偏角 */
        float v_long = s->vx - s->r * y_arm[i];
        float v_lat = s->vy + s->r * x_arm[i];
        float vl = fabsf(v_long);
        float cd_i = cosf(delta[i]), sd_i = sinf(delta[i]);
        float v_xw = v_long * cd_i + v_lat * sd_i;
        float v_yw = v_lat * cd_i - v_long * sd_i;
        float vx_ref = fmaxf(fabsf(v_xw), LOW_SPEED_REF);
        float kappa_k = (c->wheel_radius * s->wx[i] - v_xw) / vx_ref;
        float ta = v_yw / vx_ref;
        s->kappa_f[i] += (kappa_k - s->kappa_f[i]) * tire_relax;
        s->alpha_f[i] += (ta - s->alpha_f[i]) * tire_relax;
        veh_tire_mf_forces(s->kappa_f[i], s->alpha_f[i], fz[i], mu,
                           c->pacejka_b, c->pacejka_c, c->pacejka_e,
                           c->peak_slip_ratio, c->peak_slip_angle_rad,
                           &fx_w[i], &fy_w[i]);
        float lat_damp = Clamp01(vl / 1.0f);
        fy_w[i] *= lat_damp;
        /* slip = 联合滑移利用率：归一滑移 σ = max(|κ|/κ峰, |tanα|/α峰)。MF 曲线很硬，
         * σ=0.4 时轮胎力已达峰值的 99%——所以 σ 升过 0.4 就等于处于附着极限 */
        float sigma = fmaxf(fabsf(s->kappa_f[i]) / c->peak_slip_ratio,
                            fabsf(s->alpha_f[i]) / c->peak_slip_angle_rad);
        slip_util = fmaxf(slip_util, sigma);
    }
    s->slip_out = Clamp01(slip_util);

    /* 车身平面合力/合力矩 */
    float fx_b = 0.0f, fy_b = 0.0f, mz_b = 0.0f;
    for (int i = 0; i < VEH_MODEL_WHEELS; ++i)
    {
        float cd = cosf(delta[i]), sd = sinf(delta[i]);
        float fxb_i = fx_w[i] * cd - fy_w[i] * sd;
        float fyb_i = fx_w[i] * sd + fy_w[i] * cd;
        fx_b += fxb_i;
        fy_b += fyb_i;
        mz_b += x_arm[i] * fyb_i - y_arm[i] * fxb_i;
    }
    fx_b -= c->cd_a * s->vx * fabsf(s->vx)
            + c->rolling_res * (fz[0] + fz[1] + fz[2] + fz[3]) * tanhf(s->vx / 0.3f)
            + m_total * GRAV * c->road_grade;

    /* 簧载垂向观测器 */
    float f_up_fl = fz[0] - static_front - c->mass_unsprung * GRAV;
    float f_up_fr = fz[1] - static_front - c->mass_unsprung * GRAV;
    float f_up_rl = fz[2] - static_rear - c->mass_unsprung * GRAV;
    float f_up_rr = fz[3] - static_rear - c->mass_unsprung * GRAV;
    s->heave_v += ((f_up_fl + f_up_fr + f_up_rl + f_up_rr) / c->mass_sprung - 120.0f * s->heave_v) * dt;
    s->pitch_v += ((f_up_fl + f_up_fr) * c->a - (f_up_rl + f_up_rr) * c->b) / c->Iyy_pitch * dt;
    s->roll_v += ((f_up_rr + f_up_fr) * half - (f_up_rl + f_up_fl) * half) / c->Ixx_roll * dt;
    s->heave_v = Clamp(s->heave_v, -3.0f, 3.0f);
    s->pitch_v = Clamp(s->pitch_v, -3.0f, 3.0f);
    s->roll_v = Clamp(s->roll_v, -3.0f, 3.0f);
    s->heave += s->heave_v * dt;
    s->pitch += s->pitch_v * dt;
    s->roll += s->roll_v * dt;
    s->heave = Clamp(s->heave, -0.15f, 0.15f);
    s->pitch = Clamp(s->pitch, -0.3f, 0.3f);
    s->roll = Clamp(s->roll, -0.3f, 0.3f);

    /* 车身平面积分 */
    float ax = fx_b / m_total + s->r * s->vy;
    float ay = fy_b / m_total - s->r * s->vx;
    s->lateral_g = fabsf(fy_b) / (m_total * GRAV);
    /* 载荷转移跟随加速度，但带悬挂响应滞后（τ≈200ms）：太快会让转移与扭矩同步建立，
     * 起步永远突破不了附着极限，也就没有挠胎 */
    s->ax_s += (fx_b / m_total - s->ax_s) * 0.005f;
    s->ay_s += (fy_b / m_total - s->ay_s) * 0.005f;
    s->vx += ax * dt;
    s->vy += ay * dt;
    s->vy = Clamp(s->vy, -20.0f, 20.0f);
    s->r += (mz_b / c->Iz) * dt;
    s->yaw += s->r * dt;
    s->pos_x += (s->vx * cosf(s->yaw) - s->vy * sinf(s->yaw)) * dt;
    s->pos_y += (s->vx * sinf(s->yaw) + s->vy * cosf(s->yaw)) * dt;

    /* 四轮旋转积分。发动机净转矩 = 油门转矩 − 关油门拖滞转矩（发动机制动）：拖滞与转速成正比，
     * 转速降到失速转速以下线性归零（相当于变矩器低速解开，不会把发动机拖到怠速以下）。
     * 没有拖滞时，低挡带挡制动后轮的制动力矩会被动力链旋转惯量吃掉：
     * 1 挡从 55 km/h 踩死只有 0.62 g（空挡 0.94 g） */
    float drag_taper = Clamp01((rpm_now - c->idle_rpm) / (stall_rpm - c->idle_rpm));
    float t_engine = c->max_torque * s->clutch_eng
                     * (s->ped.throttle - ENGINE_BRAKE_FRACTION * (1.0f - s->ped.throttle)
                        * Clamp01(s->we / (c->rpm_limit * RPM_TO_RAD)) * drag_taper);
    if (!s->ped.running || s->gear == 0)
    {
        t_engine = 0.0f;
    }
    float t_drive_wheel = t_engine * ratio * c->final_drive * 0.5f * gb_dir;
    /* 离合接合时动力链刚性耦合：发动机惯量按 (变速比×主减速比)² 折算到轮端，均分到两个驱动轮。
     * 没有它，烧胎时轮速 0.2 s 就顶到红线；真实动力链的旋转惯量让烧胎转速是"拉"上去的 */
    float inertia_refl = c->Ie * ratio * ratio * c->final_drive * c->final_drive * 0.5f;
    const float wx_cap = 300.0f;
    /* 挂挡时驱动轮与发动机转速耦合：不得超过红线对应的轮速（到顶即断油），
     * 否则打滑时轮速会一路飙升到机械上限，车追不上就永远在烧胎 */
    const float wx_drive_cap = (s->gear != 0) ? c->rpm_limit * RPM_TO_RAD / (ratio * c->final_drive)
                                              : wx_cap;
    float t_brake[VEH_MODEL_WHEELS] = {
        s->ped.brake * c->brake_torque_front,
        s->ped.brake * c->brake_torque_front,
        s->ped.brake * c->brake_torque_rear,
        s->ped.brake * c->brake_torque_rear,
    };
    int wheels_held = 1; /* 本步结束时是否四个轮子都被制动锁住 */
    for (int i = 0; i < VEH_MODEL_WHEELS; ++i)
    {
        int is_driven = (i == driven[0] || i == driven[1]);
        float t_drive = is_driven ? t_drive_wheel : 0.0f;
        float iw_eff = c->Iw + (is_driven ? s->clutch_eng * inertia_refl : 0.0f);
        /* 不含制动、推着轮子转的净转矩：驱动转矩 − 地面纵向力的力矩 */
        float t_spin = t_drive - fx_w[i] * c->wheel_radius;
        float wx_old = s->wx[i];
        float tb = 0.0f;
        if (t_brake[i] > 0.0f)
        {
            if (fabsf(wx_old) <= WHEEL_HELD_WX && fabsf(t_spin) <= t_brake[i])
            {
                /* 接近不转且制动容量扛得住：静摩擦锁住。以前轮速一低于阈值制动转矩就归零，
                 * 刹停的车最后总以零点几 km/h 蠕行、坡上驻车会缓慢溜车 */
                s->wx[i] = 0.0f;
                continue;
            }
            /* 转动中（或静摩擦扛不住）：摩擦转矩与转动/趋势方向相反，上限是制动容量 */
            float dir = (fabsf(wx_old) <= WHEEL_HELD_WX) ? t_spin : wx_old;
            tb = (dir > 0.0f) ? -t_brake[i] : t_brake[i];
        }
        float wx_new = wx_old + (t_spin + tb) / iw_eff * dt;
        if (tb != 0.0f && wx_new * wx_old < 0.0f)
        {
            wx_new = 0.0f; /* 制动不会把轮子反转：转过头就锁住 */
        }
        float cap = is_driven ? wx_drive_cap : wx_cap;
        wx_new = Clamp(wx_new, -cap, cap);
        Sanitize(&wx_new);
        s->wx[i] = wx_new;
        wheels_held = 0;
    }
    if (s->gear >= 1)
    {
        s->wx[driven[0]] = fmaxf(s->wx[driven[0]], 0.0f);
        s->wx[driven[1]] = fmaxf(s->wx[driven[1]], 0.0f);
    }

    /* 驻车：四个轮子都被制动锁住、车身几乎静止时，整车原地不动（轮胎与地面的静摩擦）。
     * 低速下轮胎力按正则化的滑移率算、近似与速度成正比，没有这一步坡上驻车会以厘米每秒的速度溜车 */
    if (wheels_held && fabsf(s->vx) < 0.05f && fabsf(s->vy) < 0.05f && fabsf(s->r) < 0.02f)
    {
        s->vx = 0.0f;
        s->vy = 0.0f;
        s->r = 0.0f;
    }

    /* 状态清理 */
    Sanitize(&s->vx);
    Sanitize(&s->vy);
    Sanitize(&s->r);
    Sanitize(&s->we);
    Sanitize(&s->ax_s);
    Sanitize(&s->ay_s);
    s->vx = Clamp(s->vx, -15.0f, 120.0f);
    s->r = Clamp(s->r, -2.0f, 2.0f);
    s->we = Clamp(s->we, 0.0f, c->rpm_limit * RPM_TO_RAD);
    if (!isfinite(s->yaw) || !isfinite(s->pos_x) || !isfinite(s->pos_y))
    {
        s->yaw = 0.0f;
        s->pos_x = 0.0f;
        s->pos_y = 0.0f;
        s->fault = 1;
    }
    return 0;
}
