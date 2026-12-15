#include "veh_model/veh_tire_mf.h"

#include <math.h>

/* Pacejka 魔术公式（归一滑移输入）；s=1 处接近峰值。 */
float veh_tire_mf_magic(float s, float b, float c, float e)
{
    float bs = b * s;
    return sinf(c * atanf(bs - e * (bs - atanf(bs))));
}

void veh_tire_mf_forces(float kappa, float tan_alpha, float fz, float mu,
                        float b, float c, float e,
                        float kappa_peak, float tan_alpha_peak,
                        float *fx, float *fy)
{
    const float eps = 1e-6f;
    if (fz <= 0.0f || mu <= 0.0f)
    {
        *fx = 0.0f;
        *fy = 0.0f;
        return;
    }
    float s_x = kappa / (kappa_peak + eps);   /* 峰值归一，带符号 */
    float s_y = tan_alpha / (tan_alpha_peak + eps);
    float sigma = sqrtf(s_x * s_x + s_y * s_y);
    if (sigma < eps)
    {
        *fx = 0.0f;
        *fy = 0.0f;
        return;
    }
    float d = mu * fz;
    float f_res = d * veh_tire_mf_magic(sigma, b, c, e);
    /* 摩擦椭圆：合力沿滑移方向，侧向力与滑移方向相反 */
    *fx = f_res * (s_x / sigma);
    *fy = -f_res * (s_y / sigma);
}
