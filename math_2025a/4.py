import numpy as np
import pandas as pd
from deap import base, creator, tools, algorithms
from openpyxl.utils import get_column_letter


G = 9.8
M1_speed = 300.0
smoke_radius = 10.0
smoke_downspeed = 3.0
smoke_time = 20.0
True_radius = 7.0
True_height = 10.0

M1_position = np.array([20000.0, 0.0, 2000.0])
False_Target = np.array([0.0, 0.0, 0.0])
True_center = np.array([0.0, 200.0, 0.0])

FY1_position = np.array([17800.0, 0.0, 1800.0])
FY2_position = np.array([12000.0, 1400.0, 1400.0])
FY3_position = np.array([6000.0, -3000.0, 700.0])

M1_Direction_Vector = (False_Target - M1_position) / np.linalg.norm(False_Target - M1_position)

# 目标特征点
target_points = [True_center, True_center + [0.0, 0.0, True_height]]
for i in range(8):
    ang = 2 * np.pi * i / 8
    target_points.append(True_center + True_radius * np.array([np.cos(ang), np.sin(ang), 0.0]))
    target_points.append(True_center + True_radius * np.array([np.cos(ang), np.sin(ang), 0.0]) +
                     [0.0, 0.0, True_height])
target_points = np.array(target_points)

t_start, t_end, dt = 0.0, 100.0, 0.01
t_range = np.arange(t_start, t_end + dt, dt)

# 判断线段是否相交
def line_sphere_intersect(p1, p2, center, radius):
    if np.linalg.norm(p1 - center) <= radius or np.linalg.norm(p2 - center) <= radius:
        return True
    v = p2 - p1
    a = np.dot(v, v)
    b = 2 * np.dot(p1 - center, v)
    c = np.dot(p1 - center, p1 - center) - radius ** 2
    disc = b ** 2 - 4 * a * c
    if disc < 0:
        return False
    t1 = (-b - np.sqrt(disc)) / (2 * a)
    t2 = (-b + np.sqrt(disc)) / (2 * a)
    return (0 <= t1 <= 1) or (0 <= t2 <= 1)


# 评估函数
def evaluate_individual(ind):
    theta = np.array(ind)
    angle1, speed1, t_release1, t_delay1 = theta[0], theta[1], theta[2], theta[3]
    angle2, speed2, t_release2, t_delay2 = theta[4], theta[5], theta[6], theta[7]
    angle3, speed3, t_release3, t_delay3 = theta[8], theta[9], theta[10], theta[11]

    t_expl1 = t_release1 + t_delay1
    t_expl2 = t_release2 + t_delay2
    t_expl3 = t_release3 + t_delay3

    e_FY1 = np.array([np.cos(angle1), np.sin(angle1), 0.0])
    e_FY2 = np.array([np.cos(angle2), np.sin(angle2), 0.0])
    e_FY3 = np.array([np.cos(angle3), np.sin(angle3), 0.0])

    # 起爆点
    r_S1 = (FY1_position + speed1 * t_release1 * e_FY1 +
            t_delay1 * speed1 * e_FY1 - 0.5 * G * t_delay1 ** 2 * np.array([0.0, 0.0, 1.0]))
    r_S2 = (FY2_position + speed2 * t_release2 * e_FY2 +
            t_delay2 * speed2 * e_FY2 - 0.5 * G * t_delay2 ** 2 * np.array([0.0, 0.0, 1.0]))
    r_S3 = (FY3_position + speed3 * t_release3 * e_FY3 +
            t_delay3 * speed3 * e_FY3 - 0.5 * G * t_delay3 ** 2 * np.array([0.0, 0.0, 1.0]))

    is_effective = np.zeros(len(t_range), dtype=bool)
    for i, t in enumerate(t_range):
        r_M1_t = M1_position + M1_speed * t * M1_Direction_Vector
        clouds = []
        if t_expl1 <= t <= t_expl1 + smoke_time:
            clouds.append(r_S1 - smoke_downspeed* (t - t_expl1) * np.array([0.0, 0.0, 1.0]))
        if t_expl2 <= t <= t_expl2 + smoke_time:
            clouds.append(r_S2 - smoke_downspeed * (t - t_expl2) * np.array([0.0, 0.0, 1.0]))
        if t_expl3 <= t <= t_expl3 + smoke_time:
            clouds.append(r_S3 - smoke_downspeed * (t - t_expl3) * np.array([0.0, 0.0, 1.0]))
        if not clouds:
            continue
        all_covered = True
        for point in target_points:
            if not any(line_sphere_intersect(r_M1_t, point, cloud, smoke_radius) for cloud in clouds):
                all_covered = False
                break
        is_effective[i] = all_covered

    effective_indices = np.where(is_effective)[0]
    if len(effective_indices) == 0:
        return 0.0,
    total_time = 0.0
    start = effective_indices[0]
    for i in range(1, len(effective_indices)):
        if effective_indices[i] != effective_indices[i - 1] + 1:
            total_time += t_range[effective_indices[i - 1]] - t_range[start]
            start = effective_indices[i]
    total_time += t_range[effective_indices[-1]] - t_range[start]
    return total_time,


# 无人机投放位置坐标
def get_drop_points(theta):
    angle1, speed1, t_release1, _ = theta[0], theta[1], theta[2], theta[3]
    angle2, speed2, t_release2, _ = theta[4], theta[5], theta[6], theta[7]
    angle3, speed3, t_release3, _ = theta[8], theta[9], theta[10], theta[11]
    e_FY1 = np.array([np.cos(angle1), np.sin(angle1), 0.0])
    e_FY2 = np.array([np.cos(angle2), np.sin(angle2), 0.0])
    e_FY3 = np.array([np.cos(angle3), np.sin(angle3), 0.0])
    r1 = FY1_position + speed1 * t_release1 * e_FY1
    r2 = FY2_position + speed2 * t_release2 * e_FY2
    r3 = FY3_position + speed3 * t_release3 * e_FY3
    return {"FY1": r1, "FY2": r2, "FY3": r3}

# 烟雾弹引爆时位置坐标
def get_boom_points(theta):
    angle1, speed1, t_release1, t_delay1 = theta[0], theta[1], theta[2], theta[3]
    angle2, speed2, t_release2, t_delay2 = theta[4], theta[5], theta[6], theta[7]
    angle3, speed3, t_release3, t_delay3 = theta[8], theta[9], theta[10], theta[11]
    e_FY1 = np.array([np.cos(angle1), np.sin(angle1), 0.0])
    e_FY2 = np.array([np.cos(angle2), np.sin(angle2), 0.0])
    e_FY3 = np.array([np.cos(angle3), np.sin(angle3), 0.0])
    r_rel1 = FY1_position + speed1 * t_release1 * e_FY1
    r_expl1 = r_rel1 + t_delay1 * speed1 * e_FY1 - 0.5 * G * t_delay1 ** 2 * np.array([0.0, 0.0, 1.0])
    r_rel2 = FY2_position + speed2 * t_release2 * e_FY2
    r_expl2 = r_rel2 + t_delay2 * speed2 * e_FY2 - 0.5 * G * t_delay2 ** 2 * np.array([0.0, 0.0, 1.0])
    r_rel3 = FY3_position + speed3 * t_release3 * e_FY3
    r_expl3 = r_rel3 + t_delay3 * speed3 * e_FY3 - 0.5 * G * t_delay3 ** 2 * np.array([0.0, 0.0, 1.0])
    return {"FY1": r_expl1, "FY2": r_expl2, "FY3": r_expl3}


# 连续有效遮蔽时间判断
def get_effective_intervals(theta):
    angle1, speed1, t_release1, t_delay1 = theta[0], theta[1], theta[2], theta[3]
    angle2, speed2, t_release2, t_delay2 = theta[4], theta[5], theta[6], theta[7]
    angle3, speed3, t_release3, t_delay3 = theta[8], theta[9], theta[10], theta[11]
    t_expl1 = t_release1 + t_delay1
    t_expl2 = t_release2 + t_delay2
    t_expl3 = t_release3 + t_delay3
    e_FY1 = np.array([np.cos(angle1), np.sin(angle1), 0.0])
    e_FY2 = np.array([np.cos(angle2), np.sin(angle2), 0.0])
    e_FY3 = np.array([np.cos(angle3), np.sin(angle3), 0.0])
    r_S1 = (FY1_position     + speed1 * t_release1 * e_FY1 +
            t_delay1 * speed1 * e_FY1 - 0.5 * G * t_delay1 ** 2 * np.array([0.0, 0.0, 1.0]))
    r_S2 = (FY2_position + speed2 * t_release2 * e_FY2 +
            t_delay2 * speed2 * e_FY2 - 0.5 * G * t_delay2 ** 2 * np.array([0.0, 0.0, 1.0]))
    r_S3 = (FY3_position + speed3 * t_release3 * e_FY3 +
            t_delay3 * speed3 * e_FY3 - 0.5 * G * t_delay3 ** 2 * np.array([0.0, 0.0, 1.0]))
    is_effective = np.zeros(len(t_range), dtype=bool)
    for i, t in enumerate(t_range):
        r_M1_t = M1_position + M1_speed * t * M1_Direction_Vector
        clouds = []
        if t_expl1 <= t <= t_expl1 + smoke_time:
            clouds.append(r_S1 - smoke_downspeed* (t - t_expl1) * np.array([0.0, 0.0, 1.0]))
        if t_expl2 <= t <= t_expl2 + smoke_time:
            clouds.append(r_S2 - smoke_downspeed * (t - t_expl2) * np.array([0.0, 0.0, 1.0]))
        if t_expl3 <= t <= t_expl3 + smoke_time:
            clouds.append(r_S3 - smoke_downspeed * (t - t_expl3) * np.array([0.0, 0.0, 1.0]))
        if not clouds:
            continue
        all_covered = True
        for point in target_points:
            if not any(line_sphere_intersect(r_M1_t, point, cloud, smoke_radius) for cloud in clouds):
                all_covered = False
                break
        is_effective[i] = all_covered
    effective_indices = np.where(is_effective)[0]
    intervals = []
    if len(effective_indices) == 0:
        return intervals
    start = effective_indices[0]
    for i in range(1, len(effective_indices)):
        if effective_indices[i] != effective_indices[i - 1] + 1:
            intervals.append((t_range[start], t_range[effective_indices[i - 1]]))
            start = effective_indices[i]
    intervals.append((t_range[start], t_range[effective_indices[-1]]))
    return intervals


# 设定算法变量的上下限
BOUND_LOW = [0.05, 80, 0.5, 0.3, 4.0, 70, 10, 5, 1.6, 80, 20, 5]
BOUND_UP = [0.15, 120, 1.0, 0.6, 4.5, 90, 15, 9, 2.2, 120, 30, 8]

creator.create("FitnessMax", base.Fitness, weights=(1.0,))
creator.create("Individual", list, fitness=creator.FitnessMax)

toolbox = base.Toolbox()
for i in range(12):
    toolbox.register(f"attr_{i}", np.random.uniform, BOUND_LOW[i], BOUND_UP[i])
toolbox.register("individual", tools.initCycle, creator.Individual,
                 [getattr(toolbox, f"attr_{j}") for j in range(12)], n=1)
toolbox.register("population", tools.initRepeat, list, toolbox.individual)
toolbox.register("evaluate", evaluate_individual)
toolbox.register("mate", tools.cxSimulatedBinaryBounded, eta=20.0, low=BOUND_LOW, up=BOUND_UP)
toolbox.register("mutate", tools.mutPolynomialBounded, low=BOUND_LOW, up=BOUND_UP, eta=20.0, indpb=0.2)
toolbox.register("select", tools.selTournament, tournsize=3)


#  主函数，设定算法参数
def main():
    pop = toolbox.population(n=200)
    hof = tools.HallOfFame(1)
    stats = tools.Statistics(lambda ind: ind.fitness.values)
    stats.register("avg", np.mean)
    stats.register("max", np.max)
    algorithms.eaSimple(pop, toolbox, cxpb=0.8, mutpb=0.2, ngen=200,
                        stats=stats, halloffame=hof, verbose=True)
    return hof[0]


# 主程序入口
if __name__ == "__main__":
    print("=== A4 遗传算法优化开始 ===")
    best_ind = main()
    best_theta = np.array(best_ind)
    print("\n=== 最优个体 ===")
    print(best_theta)
    print("=== 最大遮蔽时间 ===")
    print(best_ind.fitness.values[0])

    print("\n=== 投放点坐标 (m) ===")
    for name, pos in get_drop_points(best_theta).items():
        print(f"{name}: {pos}")

    print("\n=== 起爆点坐标 (m) ===")
    for name, pos in get_boom_points(best_theta).items():
        print(f"{name}: {pos}")

    print("\n=== 有效遮蔽区间 (s) ===")
    for start, end in get_effective_intervals(best_theta):
        print(f"{start:.2f} -> {end:.2f}  持续 {end - start:.2f}s")

    # excle格式导出
    release_dict = get_drop_points(best_theta)
    explosion_dict = get_boom_points(best_theta)
    intervals = get_effective_intervals(best_theta)

    main_data = {
        "无人机编号": ["FY1", "FY2", "FY3"],
        "飞行方向角 (deg)": [np.rad2deg(best_theta[i * 4]) for i in range(3)],
        "飞行速度 (m/s)": [best_theta[i * 4 + 1] for i in range(3)],
        "投放点 x (m)": [release_dict[f"FY{i + 1}"][0] for i in range(3)],
        "投放点 y (m)": [release_dict[f"FY{i + 1}"][1] for i in range(3)],
        "投放点 z (m)": [release_dict[f"FY{i + 1}"][2] for i in range(3)],
        "起爆点 x (m)": [explosion_dict[f"FY{i + 1}"][0] for i in range(3)],
        "起爆点 y (m)": [explosion_dict[f"FY{i + 1}"][1] for i in range(3)],
        "起爆点 z (m)": [explosion_dict[f"FY{i + 1}"][2] for i in range(3)],
        "有效遮蔽时长 (s)": [best_ind.fitness.values[0]] * 3
    }

    df_main = pd.DataFrame(main_data)
    df_intervals = pd.DataFrame(intervals, columns=["起始时间 (s)", "结束时间 (s)"])
    df_intervals["持续时间 (s)"] = df_intervals["结束时间 (s)"] - df_intervals["起始时间 (s)"]

    with pd.ExcelWriter("result4.xlsx", engine="openpyxl") as writer:
        df_main.to_excel(writer, sheet_name="主要结果", index=False)
        df_intervals.to_excel(writer, sheet_name="遮蔽区间", index=False)
        # 自适应列宽
        for sheet_name in writer.sheets:
            worksheet = writer.sheets[sheet_name]
            for i, col in enumerate(worksheet.columns):
                max_length = max(len(str(cell.value)) for cell in col)
                worksheet.column_dimensions[get_column_letter(i + 1)].width = max_length + 2

    print("\n=== Excel 文件已保存：result2.xlsx ===")