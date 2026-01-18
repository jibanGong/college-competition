import numpy as np
import pandas as pd
from scipy.optimize import differential_evolution, NonlinearConstraint


True_center = np.array([0.0, 200.0, 5.0])
M1_position = np.array([20000.0, 0.0, 2000.0])
M1_speed = 300.0
m1_dist = np.linalg.norm(M1_position)
M1_Direction_Vector = -M1_position / m1_dist
m1_end_time = m1_dist / M1_speed

FY1_position = np.array([17800.0, 0.0, 1800.0])
fy1_speed_min = 70.0
fy1_speed_max = 140.0
smoke_radius = 10.0
smoke_time = 20.0
smoke_downspeed = 3.0
drop_interval_min = 1.0
time_step = 0.01
t_range = np.arange(0.0, m1_end_time + time_step, time_step)
G = 9.8

#  目标特征点
target_points = []
for i in range(8):
    ang = 2 * np.pi * i / 8
    target_points.append(True_center + smoke_radius *
                         np.array([np.cos(ang), np.sin(ang), 0.0]))
    target_points.append(True_center + smoke_radius *
                         np.array([np.cos(ang), np.sin(ang), 0.0]) +
                         np.array([0.0, 0.0, smoke_time]))
target_points = np.array(target_points)  # (16, 3)

# 求解导弹位置坐标
def get_missile_pos(t):
    if t >= m1_end_time:
        return np.array([0.0, 0.0, 0.0])
    return M1_position + M1_speed * t * M1_Direction_Vector

# 求解无人机位置坐标
def get_fy1_pos(t, fy1_speed, fy1_angle):
    fy1_dir = np.array([np.cos(fy1_angle), np.sin(fy1_angle), 0.0])
    fy1_pos = FY1_position + fy1_speed * t * fy1_dir
    fy1_pos[2] = FY1_position[2]
    return fy1_pos

# 判断烟雾是否遮蔽导弹视线
def is_smoke_effective(t, t_det, p_det, m1_pos):
    if t >= m1_end_time or t < t_det or t > t_det + smoke_time:
        return False
    # 烟幕中心
    smoke_center = p_det - np.array([0.0, 0.0, smoke_downspeed * (t - t_det)])
    if smoke_center[2] < 0:
        return False
    # 线段-球相交快速判定
    for point in target_points:
        line_vec = point - m1_pos
        line_len_sq = np.dot(line_vec, line_vec)
        if line_len_sq < 1e-6:
            continue
        vec_m1_smoke = m1_pos - smoke_center
        a = line_len_sq
        b = 2 * np.dot(vec_m1_smoke, line_vec)
        c = np.dot(vec_m1_smoke, vec_m1_smoke) - smoke_radius ** 2
        disc = b ** 2 - 4 * a * c
        if disc < 0:
            continue
        sqrt_disc = np.sqrt(disc)
        lam1 = (-b - sqrt_disc) / (2 * a)
        lam2 = (-b + sqrt_disc) / (2 * a)
        if (0 <= lam1 <= 1) or (0 <= lam2 <= 1):
            return True
    return False


# 适应度函数
def fitness_function(vars):
    fy1_speed, fy1_angle = vars[0], vars[1]
    Time_drop1, Time_drop2, Time_drop3 = vars[2], vars[3], vars[4]
    Time_boom1, Time_boom2, Time_boom3 = vars[5], vars[6], vars[7]

    t_det1 = Time_drop1 + Time_boom1
    t_det2 = Time_drop2 + Time_boom2
    t_det3 = Time_drop3 + Time_boom3

    p_drop1 = get_fy1_pos(Time_drop1, fy1_speed, fy1_angle)
    p_drop2 = get_fy1_pos(Time_drop2, fy1_speed, fy1_angle)
    p_drop3 = get_fy1_pos(Time_drop3, fy1_speed, fy1_angle)

    # 起爆点
    g_vec = np.array([0.0, 0.0, 1.0])
    p_det1 = p_drop1 + fy1_speed * Time_boom1 * np.array([np.cos(fy1_angle), np.sin(fy1_angle), 0.0]) \
             - 0.5 * G * Time_boom1 ** 2 * g_vec
    p_det2 = p_drop2 + fy1_speed * Time_boom2 * np.array([np.cos(fy1_angle), np.sin(fy1_angle), 0.0]) \
             - 0.5 * G * Time_boom2 ** 2 * g_vec
    p_det3 = p_drop3 + fy1_speed * Time_boom3 * np.array([np.cos(fy1_angle), np.sin(fy1_angle), 0.0]) \
             - 0.5 * G * Time_boom3 ** 2 * g_vec

    total_eff = 0.0
    for t in t_range:
        if t >= m1_end_time:
            break
        m1_pos = get_missile_pos(t)
        if any(is_smoke_effective(t, t_det, p_det, m1_pos)
               for t_det, p_det in [(t_det1, p_det1), (t_det2, p_det2), (t_det3, p_det3)]):
            total_eff += time_step

    return -float(total_eff)


# 约束条件
def make_constraints():
    return [
        NonlinearConstraint(lambda v: v[0] - fy1_speed_min, 0, np.inf),
        NonlinearConstraint(lambda v: fy1_speed_max - v[0], 0, np.inf),
        NonlinearConstraint(lambda v: v[3] - v[2] - drop_interval_min, 0, np.inf),
        NonlinearConstraint(lambda v: v[4] - v[3] - drop_interval_min, 0, np.inf),
        NonlinearConstraint(lambda v: v[5], 0, np.inf),
        NonlinearConstraint(lambda v: v[6], 0, np.inf),
        NonlinearConstraint(lambda v: v[7], 0, np.inf),
        NonlinearConstraint(lambda v: m1_end_time - (v[2] + v[5] + smoke_time), 0, np.inf),
        NonlinearConstraint(lambda v: m1_end_time - (v[3] + v[6] + smoke_time), 0, np.inf),
        NonlinearConstraint(lambda v: m1_end_time - (v[4] + v[7] + smoke_time), 0, np.inf),
        NonlinearConstraint(lambda v: (v[3] + v[6]) - (v[2] + v[5]), 0, np.inf),
        NonlinearConstraint(lambda v: (v[4] + v[7]) - (v[3] + v[6]), 0, np.inf)
    ]


# 主程序入口
if __name__ == "__main__":
    bounds = [(70, 140), (0, np.pi),
              (0, m1_end_time - smoke_time), (0, m1_end_time - smoke_time), (0, m1_end_time - smoke_time),
              (0, 10), (0, 10), (0, 10)]

    print("开始优化...")
    result = differential_evolution(
        fitness_function, bounds, constraints=make_constraints(),
        popsize=150, maxiter=300, tol=1e-4, mutation=(0.5, 1.0),
        recombination=0.8, seed=42, disp=True
    )

    best_vars = result.x
    fy1_speed_opt, fy1_angle_opt = best_vars[0], best_vars[1]
    fy1_dir_deg = np.rad2deg(fy1_angle_opt)
    Time_drop_opt = best_vars[2:5]
    Time_boom_opt = best_vars[5:8]
    t_det_opt = Time_drop_opt + Time_boom_opt

    # 投放/起爆坐标
    p_drop_opt = [get_fy1_pos(Time_drop_opt[i], fy1_speed_opt, fy1_angle_opt) for i in range(3)]
    g_vec = np.array([0.0, 0.0, 1.0])
    p_det_opt = [p_drop_opt[i] + fy1_speed_opt * Time_boom_opt[i] *
                 np.array([np.cos(fy1_angle_opt), np.sin(fy1_angle_opt), 0.0]) -
                 0.5 * G * Time_boom_opt[i] ** 2 * g_vec for i in range(3)]

    # 单弹有效时间
    eff_time = [sum(time_step for t in t_range if is_smoke_effective(t, t_det_opt[i], p_det_opt[i],
                                                                    get_missile_pos(t))) for i in range(3)]

    print(f"\n=== 最终结果===")
    print(f"无人机运动方向: {fy1_dir_deg:.2f} °")
    print(f"无人机运动速度: {fy1_speed_opt:.2f} m/s")
    for i in range(3):
        print(f"\n烟幕干扰弹{i+1}:")
        print(f"  投放点坐标: ({p_drop_opt[i][0]:.1f}, {p_drop_opt[i][1]:.1f}, {p_drop_opt[i][2]:.1f}) m")
        print(f"  起爆点坐标: ({p_det_opt[i][0]:.1f}, {p_det_opt[i][1]:.1f}, {p_det_opt[i][2]:.1f}) m")
        print(f"  有效干扰时长: {eff_time[i]:.2f} s")
    print(f"\n总有效遮蔽时间: {-result.fun:.2f} s")

    # Excel 输出
    df = pd.DataFrame({
        '无人机运动方向': [fy1_dir_deg, '', '', ''],
        '无人机运动速度 (m/s)': [fy1_speed_opt, '', '', ''],
        '烟幕干扰弹编号': [1, 2, 3, ''],
        '烟幕干扰弹投放点的x坐标 (m)': [p[0] for p in p_drop_opt] + [''],
        '烟幕干扰弹投放点的y坐标 (m)': [p[1] for p in p_drop_opt] + [''],
        '烟幕干扰弹投放点的z坐标 (m)': [p[2] for p in p_drop_opt] + [''],
        '烟幕干扰弹起爆点的x坐标 (m)': [p[0] for p in p_det_opt] + [''],
        '烟幕干扰弹起爆点的y坐标 (m)': [p[1] for p in p_det_opt] + [''],
        '烟幕干扰弹起爆点的z坐标 (m)': [p[2] for p in p_det_opt] + [''],
        '有效干扰时长 (s)': eff_time + ['']
    })
    df.to_excel("result1.xlsx", index=False, engine="openpyxl")
    print("\n结果已保存到 result1.xlsx")