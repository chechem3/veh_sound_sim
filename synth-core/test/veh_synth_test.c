/* C 冒烟测试（AC1 的一部分）：不依赖音频设备，验证核心的基本安全性质。
 * 更重的数值验证（点火频率、滑胎增益曲线、输入拒绝）在 host-pc/tools 里做。 */
#include "veh_sound/veh_synth.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int g_fail = 0;

#define CHECK(cond, msg)                                  \
    do                                                    \
    {                                                     \
        if (!(cond))                                      \
        {                                                 \
            printf("FAIL: %s\n", msg);                    \
            g_fail = 1;                                   \
        }                                                 \
    } while (0)

int main(void)
{
    unsigned char *buf = (unsigned char *)calloc((size_t)veh_synth_state_bytes(), 1);
    CHECK(buf != NULL, "state buffer allocated");
    CHECK(veh_synth_init(buf) == 0, "init ok");

    /* 冒烟采样：3 秒 400 Hz 正弦环，代替真实滑胎采样 */
    enum
    {
        N = 1764
    };
    static float loop[N];
    for (int i = 0; i < N; ++i)
    {
        loop[i] = 0.5f * sinf(6.2831853f * 400.0f * (float)i / (float)VEH_SOUND_SAMPLE_RATE);
    }
    veh_synth_set_skid_sample(buf, loop, N);

    VehSoundInput in;
    memset(&in, 0, sizeof(in));
    in.rpm = 3000.0f;
    in.throttle = 0.3f;
    in.speed = 60.0f;
    in.slip = 0.8f;
    in.surface = VEH_SURFACE_ASPHALT;
    in.grass = false;
    in.running = true;
    in.cranking = false;
    in.stall = 0.0f;
    in.slip_angle = 0.0f;

    enum
    {
        FRAMES = 44100
    };
    static float out[FRAMES];
    CHECK(veh_synth_render(buf, &in, out, FRAMES) == 0, "render ok");
    double sum2 = 0.0;
    int nan_count = 0;
    for (int i = 0; i < FRAMES; ++i)
    {
        if (!isfinite(out[i]))
        {
            ++nan_count;
        }
        sum2 += (double)out[i] * out[i];
    }
    CHECK(nan_count == 0, "no NaN in output");
    double rms = sqrt(sum2 / FRAMES);
    CHECK(rms > 0.01 && rms < 1.0, "output audible and bounded");

    /* 输入拒绝：NaN 与负转速都返回 <0，且输出保持可听、无 NaN */
    VehSoundInput bad = in;
    bad.rpm = NAN;
    float bad_out[256];
    CHECK(veh_synth_render(buf, &bad, bad_out, 256) < 0, "NaN rpm rejected");
    CHECK(veh_synth_last_fault(buf) == 1, "fault flag set");
    for (int i = 0; i < 256; ++i)
    {
        CHECK(isfinite(bad_out[i]), "no NaN while clamped");
    }
    bad.rpm = -500.0f;
    CHECK(veh_synth_render(buf, &bad, bad_out, 256) < 0, "negative rpm rejected");
    bad.rpm = in.rpm;
    CHECK(veh_synth_render(buf, &bad, bad_out, 256) == 0, "valid input accepted again");
    CHECK(veh_synth_last_fault(buf) == 0, "fault flag cleared");

    /* preset 校验：坏版本号拒绝、合法值接受 */
    VehSoundPreset p;
    memset(&p, 0, sizeof(p));
    p.format_version = 999u;
    CHECK(veh_synth_set_preset(buf, &p) < 0, "bad preset rejected");
    p.format_version = VEH_SOUND_FORMAT_VERSION;
    p.rpm_limit = 7000.0f;
    p.engine_gain = 1.0f;
    p.tire_gain = 1.2f;
    p.skid_threshold = 0.3f;
    p.skid_pitch_mode = 1;
    for (int i = 0; i < VEH_SURFACE_COUNT; ++i)
    {
        p.surface_gain[i] = 1.0f;
    }
    CHECK(veh_synth_set_preset(buf, &p) == 0, "good preset accepted");

    if (g_fail == 0)
    {
        printf("smoke OK\n");
    }
    return g_fail;
}
