import numpy as np

# 导弹M1
M1_position = np.array([20000.0, 0.0, 2000.0])
M1_speed = 300.0
False_Target = np.array([0.0, 0.0, 0.0])
# 导弹飞行方向单位向量
M1_Direction_Vector = (False_Target - M1_position) / np.linalg.norm(False_Target - M1_position)
M1_V_VECTOR = M1_speed * M1_Direction_Vector

# 无人机FY1
FY1_position = np.array([17800.0, 0.0, 1800.0])

# 真实目标 (圆柱体)
True_center = np.array([0.0, 200.0, 0.0])
True_radius = 7.0
True_height = 10.0

# 烟幕
smoke_radius = 10.0
smoke_downspeed = 3.0
smoke_time = 20.0

# 重力加速度, m/s^2
G = 9.8

# 无人机飞行速度， m/s
FY1_speed = 120.0
# 投放时间, s
Time_drop = 1.5
# 引爆时间, s
Time_boom = 3.6


# 几何判断函数

def get_missile_pos(t):
    """计算t时刻导弹M1的位置"""
    return M1_position  + M1_V_VECTOR * t


def dist_point_to_segment(p, a, b):
    """计算点p到线段ab的最短距离"""
    ap = p - a
    ab = b - a
    ab_len_sq = np.dot(ab, ab)
    if ab_len_sq == 0.0:
        return np.linalg.norm(ap)

    t = np.dot(ap, ab) / ab_len_sq
    if t < 0.0:
        return np.linalg.norm(p - a)
    elif t > 1.0:
        return np.linalg.norm(p - b)

    projection = a + t * ab
    return np.linalg.norm(p - projection)


def check_segment_sphere_intersection(a, b, sphere_center, sphere_radius):
    """检查线段ab是否与球体相交"""
    dist = dist_point_to_segment(sphere_center, a, b)
    return dist <= sphere_radius


# 主程序入口
if __name__ == "__main__":
    # No.1: 计算无人机飞行速度矢量
    fy1_direction_xy = False_Target[:2] - FY1_position[:2]
    fy1_direction_vector = np.append(fy1_direction_xy / np.linalg.norm(fy1_direction_xy), 0)
    v_fy1_vector = FY1_speed * fy1_direction_vector

    # No.2: 计算干扰弹投放点
    p_drop = FY1_position + v_fy1_vector * Time_drop

    # No.3: 计算干扰弹起爆点和起爆时间
    t_det = Time_drop + Time_boom
    p_det = p_drop + v_fy1_vector * Time_boom - np.array([0, 0, 0.5 * G * Time_boom ** 2])

    print("--- 问题一 计算参数 ---")
    print(f"无人机速度矢量: ({v_fy1_vector[0]:.2f}, {v_fy1_vector[1]:.2f}, {v_fy1_vector[2]:.2f}) m/s")
    print(f"干扰弹投放点: ({p_drop[0]:.2f}, {p_drop[1]:.2f}, {p_drop[2]:.2f})")
    print(f"干扰弹起爆点: ({p_det[0]:.2f}, {p_det[1]:.2f}, {p_det[2]:.2f})")
    print(f"干扰弹起爆时刻: {t_det:.2f} s")
    print("-" * 20)


    target_points = np.array([
        # 下表面
        [True_center[0] + True_radius, True_center[1], 0],
        [True_center[0] - True_radius, True_center[1], 0],
        [True_center[0], True_center[1] + True_radius, 0],
        [True_center[0], True_center[1] - True_radius, 0],
        # 上表面
        [True_center[0] + True_radius, True_center[1], True_height],
        [True_center[0] - True_radius, True_center[1], True_height],
        [True_center[0], True_center[1] + True_radius, True_height],
        [True_center[0], True_center[1] - True_radius, True_height],
    ])

    # No.4: 在烟幕持续时间内进行模拟，计算总遮蔽时长
    total_obscuration_time = 0.0
    time_step = 0.0001

    simulation_start_time = t_det
    simulation_end_time = t_det + smoke_time

    for t_current in np.arange(simulation_start_time, simulation_end_time, time_step):
        p_missile = get_missile_pos(t_current)
        p_smoke_center = p_det - np.array([0, 0, smoke_downspeed * (t_current - t_det)])

        all_points_obscured = True
        for point in target_points:
            if not check_segment_sphere_intersection(p_missile, point, p_smoke_center, smoke_radius):
                all_points_obscured = False
                break  # 只要有一个点没被挡住，就立即判定为无效遮蔽，跳出内层循环

        if all_points_obscured:
            total_obscuration_time += time_step

    print(f"烟幕对M1的有效遮蔽时长为: {total_obscuration_time:.4f} s")