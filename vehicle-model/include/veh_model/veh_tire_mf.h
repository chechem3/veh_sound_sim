/* veh_tire_mf —— Pacejka 魔术公式（峰值归一简化版），每轮纵/侧联合滑移（内部接口）。
 *
 * 滑移量按峰值归一：s_x = κ/κ_peak，s_y = tanα/α_peak_tan；
 * 合成 σ = hypot(s_x, s_y)；合力 D×mf(σ) 沿滑移方向分配（摩擦椭圆）。
 * mf(s) = sin(C·atan(B·s − E·(B·s − atan(B·s))))，峰值在 s≈1。
 */
#ifndef VEH_TIRE_MF_H
#define VEH_TIRE_MF_H

#ifdef __cplusplus
extern "C"
{
#endif

/* 联合滑移轮胎力（轮坐标系）。
 * kappa：纵向滑移率（带符号）；tan_alpha：侧偏正切（带符号）；
 * fz：垂向载荷 N（>=0）；mu：路面附着系数；
 * b/c/e：魔术公式系数；kappa_peak / tan_alpha_peak：峰值滑移；
 * 输出：fx（纵向，前驱为正）、fy（侧向，指向滑移的反方向）。 */
void veh_tire_mf_forces(float kappa, float tan_alpha, float fz, float mu,
                        float b, float c, float e,
                        float kappa_peak, float tan_alpha_peak,
                        float *fx, float *fy);

/* 魔术公式本体（输入为按峰值归一的滑移量）；滑动水平、峰值校准等场合直接取用。 */
float veh_tire_mf_magic(float s, float b, float c, float e);

#ifdef __cplusplus
}
#endif

#endif /* VEH_TIRE_MF_H */
