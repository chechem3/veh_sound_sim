/* veh_model C 单元测试：参数校验（AC4）、确定性（AC3）、基础物理冒烟、换挡互锁、驻车、起动机。
 * 更重的物理断言在 host-pc/tools/verify_model_physics.py。
 */
#include "veh_model/veh_model.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int g_fail = 0;

#define CHECK(cond, msg)                                 \
    do                                                   \
    {                                                    \
        if (!(cond))                                     \
        {                                                \
            printf("FAIL: %s\n", msg);                   \
            g_fail = 1;                                  \
        }                                                \
    } while (0)

static VehModelConfig default_config(void)
{
    VehModelConfig c;
    memset(&c, 0, sizeof(c));
    c.format_version = VEH_MODEL_FORMAT_VERSION;
    c.mass_sprung = 1150.0f;
    c.mass_unsprung = 40.0f;
    c.a = 1.1f;
    c.b = 1.4f;
    c.track_width = 1.5f;
    c.cg_height = 0.5f;
    c.wheel_radius = 0.31f;
    c.Iz = 1800.0f;
    c.Iw = 1.2f;
    c.Ixx_roll = 550.0f;
    c.Iyy_pitch = 1600.0f;
    c.gear_ratios[0] = 3.4f;
    c.gear_ratios[1] = 2.0f;
    c.gear_ratios[2] = 1.4f;
    c.gear_ratios[3] = 1.0f;
    c.gear_ratios[4] = 0.8f;
    c.reverse_ratio = 3.2f;
    c.final_drive = 3.9f;
    c.Ie = 0.25f;
    c.clutch_capacity = 350.0f;
    c.max_torque = 320.0f;
    c.idle_rpm = 900.0f;
    c.shift_up_rpm = 5600.0f;
    c.shift_down_rpm = 1800.0f;
    c.rpm_limit = 7200.0f;
    c.pacejka_b = 9.0f;
    c.pacejka_c = 1.5f;
    c.pacejka_e = 0.96f;
    c.peak_slip_ratio = 0.11f;
    c.peak_slip_angle_rad = 0.14f;
    c.mu_scale[0] = 1.0f;
    c.mu_scale[1] = 0.75f;
    c.mu_scale[2] = 0.85f;
    c.mu_scale[3] = 0.3f;
    c.mu_scale[4] = 0.6f;
    c.mu_scale[5] = 0.55f;
    c.mu_scale[6] = 0.45f;
    for (int i = 0; i < VEH_MODEL_WHEELS; ++i)
    {
        c.k_spring[i] = 45000.0f;
        c.c_damper[i] = 2200.0f;
    }
    c.brake_torque_front = 1400.0f;
    c.brake_torque_rear = 900.0f;
    c.max_steer_deg = 30.0f;
    c.steer_rate = 120.0f;
    c.cd_a = 0.65f;
    c.rolling_res = 0.013f;
    c.road_grade = 0.0f;
    c.driven_axle = VEH_MODEL_AXLE_REAR;
    return c;
}

static void set_pedals(VehModelPedals *p, float throttle, float brake, float steer)
{
    memset(p, 0, sizeof(*p));
    p->throttle = throttle;
    p->brake = brake;
    p->steer = steer;
    p->gear_request = 0;
    p->auto_gearbox = true;
    p->surface = VEH_MODEL_SURFACE_ASPHALT;
    p->running = true;
    p->cranking = false;
}

/* 跑 n 步并返回速度（km/h）；slip 峰值与步数统计写到 out 参数（可为 NULL） */
static float drive(void *st, VehModelPedals *p, int steps, float *slip_peak, int *slip_steps)
{
    float last_kmh = 0.0f;
    if (slip_peak)
        *slip_peak = 0.0f;
    if (slip_steps)
        *slip_steps = 0;
    for (int i = 0; i < steps; ++i)
    {
        veh_model_set_pedals(st, p);
        veh_model_step(st);
        VehModelOut out;
        veh_model_out(st, &out);
        last_kmh = out.speed_kmh;
        if (slip_peak && out.slip > *slip_peak)
            *slip_peak = out.slip;
        if (slip_steps && out.slip > 0.5f)
            (*slip_steps)++;
    }
    return last_kmh;
}

int main(void)
{
    /* ---- AC4：config 校验 ---- */
    {
        unsigned char *buf = (unsigned char *)calloc((size_t)veh_model_state_bytes(), 1);
        VehModelConfig c = default_config();
        CHECK(veh_model_init(buf, &c) == 0, "valid config accepted");

        c.format_version = 99u;
        CHECK(veh_model_init(buf, &c) < 0, "bad format_version rejected");
        c = default_config();

        c.mass_sprung = 0.0f;
        CHECK(veh_model_init(buf, &c) < 0, "mass_sprung=0 rejected");
        c = default_config();

        c.gear_ratios[0] = -1.0f;
        CHECK(veh_model_init(buf, &c) < 0, "non-positive gear ratio rejected");
        c = default_config();

        c.mu_scale[VEH_MODEL_SURFACE_ICE] = 0.0f;
        CHECK(veh_model_init(buf, &c) < 0, "non-positive mu rejected");
        c = default_config();

        c.pacejka_e = NAN;
        CHECK(veh_model_init(buf, &c) < 0, "NaN pacejka_e rejected");
        c = default_config();

        c.shift_up_rpm = NAN;
        CHECK(veh_model_init(buf, &c) < 0, "NaN shift_up_rpm rejected");
        c = default_config();

        /* 被拒绝的 init 不改动已运行的状态：buf 经历了多次拒绝，之后与从未被拒绝的孪生状态逐位一致 */
        c = default_config();
        unsigned char *twin = (unsigned char *)calloc((size_t)veh_model_state_bytes(), 1);
        CHECK(veh_model_init(twin, &c) == 0, "twin init ok");
        VehModelPedals p;
        VehModelOut oa, ob;
        /* 清掉填充字节：veh_model_out 不写它们，栈上的不确定内容会干扰逐位比较 */
        memset(&oa, 0, sizeof(oa));
        memset(&ob, 0, sizeof(ob));
        int mismatch = 0;
        for (int i = 0; i < 600; ++i)
        {
            set_pedals(&p, i < 400 ? 1.0f : 0.4f, 0.0f, i >= 300 ? 0.3f : 0.0f);
            veh_model_set_pedals(buf, &p);
            veh_model_set_pedals(twin, &p);
            veh_model_step(buf);
            veh_model_step(twin);
            veh_model_out(buf, &oa);
            veh_model_out(twin, &ob);
            if (memcmp(&oa, &ob, sizeof(oa)) != 0)
            {
                mismatch = 1;
            }
        }
        CHECK(mismatch == 0, "rejected init leaves a running state untouched");

        /* 从未成功 init 的状态：step 被拒绝，输出保持静止 */
        unsigned char *fresh = (unsigned char *)calloc((size_t)veh_model_state_bytes(), 1);
        c.mass_sprung = 0.0f;
        CHECK(veh_model_init(fresh, &c) < 0, "mass_sprung=0 rejected on fresh buffer");
        set_pedals(&p, 1.0f, 0.0f, 0.0f);
        int refused = 1;
        for (int i = 0; i < 100; ++i)
        {
            veh_model_set_pedals(fresh, &p);
            if (veh_model_step(fresh) >= 0)
            {
                refused = 0;
            }
        }
        VehModelOut rest;
        memset(&rest, 0, sizeof(rest));
        veh_model_out(fresh, &rest);
        CHECK(refused, "step on a never-initialized state is refused");
        CHECK(rest.rpm == 0.0f && rest.speed_kmh == 0.0f && rest.slip == 0.0f,
              "never-initialized state stays at rest");
        free(fresh);
        free(twin);
        free(buf);
    }

    /* ---- AC3：确定性（两份状态跑同一段序列，输出逐位相同） ---- */
    {
        size_t nbytes = (size_t)veh_model_state_bytes();
        unsigned char *a = (unsigned char *)calloc(nbytes, 1);
        unsigned char *b = (unsigned char *)calloc(nbytes, 1);
        VehModelConfig c = default_config();
        CHECK(veh_model_init(a, &c) == 0, "init a ok");
        CHECK(veh_model_init(b, &c) == 0, "init b ok");

        const int steps = 3000;
        VehModelOut *out_a = (VehModelOut *)calloc((size_t)steps, sizeof(VehModelOut));
        VehModelOut *out_b = (VehModelOut *)calloc((size_t)steps, sizeof(VehModelOut));
        for (int rep = 0; rep < 2; ++rep)
        {
            void *st = rep == 0 ? (void *)a : (void *)b;
            VehModelOut *sink = rep == 0 ? out_a : out_b;
            for (int i = 0; i < steps; ++i)
            {
                VehModelPedals p;
                /* 油门/刹车/转向随时间变化的一段序列 */
                set_pedals(&p, i < 1200 ? 1.0f : 0.0f, i >= 1200 && i < 1800 ? 0.6f : 0.0f,
                           i >= 600 && i < 1000 ? 0.4f : 0.0f);
                veh_model_set_pedals(st, &p);
                veh_model_step(st);
                veh_model_out(st, &sink[i]);
            }
        }
        CHECK(memcmp(out_a, out_b, (size_t)steps * sizeof(VehModelOut)) == 0,
              "two runs bitwise identical");
        free(out_a);
        free(out_b);
        free(a);
        free(b);
    }

    /* ---- 基础物理冒烟 ---- */
    {
        unsigned char *buf = (unsigned char *)calloc((size_t)veh_model_state_bytes(), 1);
        VehModelConfig c = default_config();
        veh_model_init(buf, &c);

        /* 全油门起步：2 秒内车速上来，且起步段打滑（驱动力超出后轴附着） */
        VehModelPedals p;
        set_pedals(&p, 1.0f, 0.0f, 0.0f);
        float slip_peak = 0.0f;
        float kmh = drive(buf, &p, 2000, &slip_peak, NULL);
        CHECK(kmh > 15.0f, "full throttle accelerates");
        CHECK(slip_peak > 0.3f, "launch spins the driven axle");

        /* 刹车：从 ~40 km/h 踩死，速度下降且抱死（slip→1） */
        set_pedals(&p, 0.0f, 0.0f, 0.0f);
        kmh = drive(buf, &p, 1500, NULL, NULL); /* 先滑行降一点速 */
        set_pedals(&p, 0.0f, 1.0f, 0.0f);
        float before = kmh;
        kmh = drive(buf, &p, 1500, &slip_peak, NULL);
        CHECK(kmh < before * 0.5f, "full brake decelerates hard");
        CHECK(slip_peak > 0.9f, "locked wheels reach slip 1");

        /* 转弯：加速到 ~30 km/h 后左转 9° → 侧向加速度与载荷右移 */
        set_pedals(&p, 0.5f, 0.0f, 0.0f);
        drive(buf, &p, 2500, NULL, NULL);
        VehModelPedals turn;
        set_pedals(&turn, 0.5f, 0.0f, 0.3f);
        VehModelOut out;
        float lat_peak = 0.0f;
        for (int i = 0; i < 1500; ++i)
        {
            veh_model_set_pedals(buf, &turn);
            veh_model_step(buf);
            veh_model_out(buf, &out);
            if (out.lateral_g > lat_peak)
            {
                lat_peak = out.lateral_g;
            }
        }
        veh_model_out(buf, &out);
        CHECK(lat_peak > 0.12f, "steering generates lateral acceleration");
        CHECK(out.fz[1] + out.fz[3] > out.fz[0] + out.fz[2],
              "left turn loads the right wheels");

        free(buf);
    }

    /* ---- 手动换挡、倒挡与互锁 ---- */
    {
        unsigned char *buf = (unsigned char *)calloc((size_t)veh_model_state_bytes(), 1);
        VehModelConfig c = default_config();
        veh_model_init(buf, &c);
        VehModelPedals p;
        VehModelOut out;

        /* 前进中（> 1 m/s）手动挂不进倒挡：gear_request 是相对请求，1 挡降一次到 N（允许），
         * 再降一次才是 R——这一步被拒绝，挡位停在 N */
        set_pedals(&p, 1.0f, 0.0f, 0.0f);
        for (int i = 0; i < 2000; ++i)
        {
            veh_model_set_pedals(buf, &p);
            veh_model_step(buf);
        }
        p.auto_gearbox = false;
        p.throttle = 0.0f;
        p.gear_request = -1;
        veh_model_set_pedals(buf, &p);
        veh_model_step(buf);
        p.gear_request = 0;
        for (int i = 0; i < 200; ++i)
        {
            veh_model_set_pedals(buf, &p);
            veh_model_step(buf);
        }
        p.gear_request = -1;
        veh_model_set_pedals(buf, &p);
        veh_model_step(buf);
        veh_model_out(buf, &out);
        CHECK(out.speed_kmh > 3.6f && out.gear == 0, "reverse refused while moving forward");

        /* 静止可挂倒挡，并能倒车加速 */
        veh_model_init(buf, &c);
        set_pedals(&p, 0.0f, 0.0f, 0.0f);
        p.auto_gearbox = false;
        p.gear_request = -1;
        veh_model_set_pedals(buf, &p);
        veh_model_step(buf);
        veh_model_out(buf, &out);
        CHECK(out.gear == -1, "reverse engages at standstill");
        p.gear_request = 0;
        p.throttle = 0.5f;
        for (int i = 0; i < 2000; ++i)
        {
            veh_model_set_pedals(buf, &p);
            veh_model_step(buf);
        }
        veh_model_out(buf, &out);
        CHECK(out.speed_kmh < -10.0f, "reverse accelerates backward");

        /* 切回自动：从 R 回空挡（自动模式不提供倒挡，否则卡在 R 上出不来） */
        p.throttle = 0.0f;
        p.auto_gearbox = true;
        for (int i = 0; i < 200; ++i)
        {
            veh_model_set_pedals(buf, &p);
            veh_model_step(buf);
        }
        veh_model_out(buf, &out);
        CHECK(out.gear == 0, "auto mode takes over from reverse into neutral");

        /* 倒车中（< −1 m/s）：R→N 允许，N→前进挡拒绝（每次换挡后离合切换计时 0.12 s，请求要等它走完） */
        p.auto_gearbox = false;
        p.gear_request = -1;
        veh_model_set_pedals(buf, &p);
        veh_model_step(buf);
        p.gear_request = 0;
        for (int i = 0; i < 200; ++i)
        {
            veh_model_set_pedals(buf, &p);
            veh_model_step(buf);
        }
        veh_model_out(buf, &out);
        CHECK(out.gear == -1, "reverse re-engages while reversing");
        p.gear_request = 1;
        veh_model_set_pedals(buf, &p);
        veh_model_step(buf);
        veh_model_out(buf, &out);
        CHECK(out.gear == 0 && out.speed_kmh < -3.6f, "neutral selectable while reversing");
        p.gear_request = 0;
        for (int i = 0; i < 200; ++i)
        {
            veh_model_set_pedals(buf, &p);
            veh_model_step(buf);
        }
        p.gear_request = 1;
        veh_model_set_pedals(buf, &p);
        veh_model_step(buf);
        veh_model_out(buf, &out);
        CHECK(out.gear == 0 && out.speed_kmh < -3.6f, "forward gear refused while reversing");

        free(buf);
    }

    /* ---- 自动挡结合、驻车、起动机 ---- */
    {
        unsigned char *buf = (unsigned char *)calloc((size_t)veh_model_state_bytes(), 1);
        VehModelConfig c = default_config();
        VehModelPedals p;
        VehModelOut out;

        /* 倒车后切回自动踩油门：车还在缓慢后退，前进挡也要马上结合。以前要等车速回到 −1 m/s 以内，
         * 空挡里只有滚动阻力，发动机空轰十几秒车都不走 */
        veh_model_init(buf, &c);
        set_pedals(&p, 0.0f, 0.0f, 0.0f);
        p.auto_gearbox = false;
        p.gear_request = -1;
        veh_model_set_pedals(buf, &p);
        veh_model_step(buf);
        p.gear_request = 0;
        p.throttle = 0.3f;
        for (int i = 0; i < 3000; ++i)
        {
            veh_model_set_pedals(buf, &p);
            veh_model_step(buf);
            veh_model_out(buf, &out);
            if (out.speed_kmh < -5.0f)
                break;
        }
        p.throttle = 0.0f;
        p.auto_gearbox = true;
        drive(buf, &p, 130, NULL, NULL); /* 自动接管：R → N */
        veh_model_out(buf, &out);
        float rollback = out.speed_kmh;
        p.throttle = 0.6f;
        int waited = 0;
        do
        {
            veh_model_set_pedals(buf, &p);
            veh_model_step(buf);
            veh_model_out(buf, &out);
            ++waited;
        } while (out.gear != 1 && waited < 3000);
        CHECK(rollback < -3.6f && rollback > -9.0f, "setup: still rolling back at 1~2.5 m/s");
        CHECK(out.gear == 1 && waited <= 300, "auto mode engages forward while still rolling back");
        drive(buf, &p, 1500, NULL, NULL);
        veh_model_out(buf, &out);
        CHECK(out.speed_kmh > 5.0f, "and pulls the car forward");

        /* 驻车：刹停后车速精确归零，松开刹车也停在原地。
         * 以前轮速一低于 0.5 rad/s 制动转矩就归零，车以零点几 km/h 蠕行 */
        veh_model_init(buf, &c);
        set_pedals(&p, 1.0f, 0.0f, 0.0f);
        drive(buf, &p, 2500, NULL, NULL);
        p.throttle = 0.0f;
        p.brake = 1.0f;
        drive(buf, &p, 4000, NULL, NULL);
        veh_model_out(buf, &out);
        CHECK(out.speed_kmh == 0.0f, "full brake brings the car to an exact stop");
        p.brake = 0.0f;
        drive(buf, &p, 2000, NULL, NULL);
        veh_model_out(buf, &out);
        CHECK(out.speed_kmh == 0.0f, "and it stays put after releasing the brake");

        /* 10% 坡上踩着刹车不溜车，松开刹车才往下走 */
        c.road_grade = 0.1f;
        veh_model_init(buf, &c);
        set_pedals(&p, 0.0f, 0.4f, 0.0f);
        drive(buf, &p, 3000, NULL, NULL);
        veh_model_out(buf, &out);
        CHECK(out.speed_kmh == 0.0f, "brake holds the car on a 10% grade");
        p.brake = 0.0f;
        drive(buf, &p, 2000, NULL, NULL);
        veh_model_out(buf, &out);
        CHECK(out.speed_kmh < -3.0f, "and it rolls back once the brake is released");

        /* 起动机：没着火时被起动机拖到约 250 rpm（以前被怠速下限顶到 900），松开起动机停转 */
        c.road_grade = 0.0f;
        veh_model_init(buf, &c);
        set_pedals(&p, 0.0f, 0.0f, 0.0f);
        p.running = false;
        p.cranking = true;
        drive(buf, &p, 600, NULL, NULL);
        veh_model_out(buf, &out);
        CHECK(out.rpm > 200.0f && out.rpm < 300.0f && !out.running, "starter cranks the engine at about 250 rpm");
        p.cranking = false;
        drive(buf, &p, 600, NULL, NULL);
        veh_model_out(buf, &out);
        CHECK(out.rpm < 1.0f, "engine stops turning when the starter is released");

        free(buf);
    }

    if (g_fail == 0)
    {
        printf("model smoke OK\n");
    }
    return g_fail;
}
