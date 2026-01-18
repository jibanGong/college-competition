import numpy as np
import pandas as pd
from deap import base, creator, tools, algorithms
from openpyxl.utils import get_column_letter
import random


G = 9.8
M_speed = 300.0
smoke_radius = 10.0
smoke_downspeed = 3.0
smoke_time = 20.0
True_radius = 7.0
True_height = 10.0

# 导弹初始位置
M_positions = {
    'M1': np.array([20000.0, 0.0, 2000.0]),
    'M2': np.array([19000.0, 600.0, 2100.0]),
    'M3': np.array([18000.0, -600.0, 1900.0])
}

# 无人机初始位置
FY_positions = {
    'FY1': np.array([17800.0, 0.0, 1800.0]),
    'FY2': np.array([12000.0, 1400.0, 1400.0]),
    'FY3': np.array([6000.0, -3000.0, 700.0]),
    'FY4': np.array([11000.0, 2000.0, 1800.0]),
    'FY5': np.array([13000.0, -2000.0, 1300.0])
}

False_Target = np.array([0.0, 0.0, 0.0])  # 假目标（原点）
True_center = np.array([0.0, 200.0, 0.0])  # 真目标下底面圆心
M_directions = {name: (False_Target - pos) / np.linalg.norm(False_Target - pos)
                for name, pos in M_positions.items()}

# 列表化名称
m_names_list = list(M_positions.keys())  # ['M1', 'M2', 'M3']
fy_names_list = list(FY_positions.keys())  # ['FY1', 'FY2', 'FY3', 'FY4', 'FY5']
m_idx_map = {m: idx for idx, m in enumerate(m_names_list)}

CUSTOM_ASSIGNMENT = {
    'FY1': ['M1'],
    'FY2': ['M2', 'M3'],
    'FY3': ['M1', 'M3'],
    'FY4': [],
    'FY5': ['M1', 'M3']
}

# 生成固定匹配矩阵（FY4行全为0）
fixed_match_matrix = np.zeros((len(fy_names_list), len(m_names_list)), dtype=int)
for fy_idx, fy_name in enumerate(fy_names_list):
    fixed_missiles = CUSTOM_ASSIGNMENT[fy_name]
    for m_name in fixed_missiles:
        m_idx = m_idx_map[m_name]
        fixed_match_matrix[fy_idx, m_idx] = 1

# ==================== 真目标特征点 ====================
target_points = [True_center, True_center + [0.0, 0.0, True_height]]
for i in range(8):
    ang = 2 * np.pi * i / 8
    target_points.append(True_center + True_radius * np.array([np.cos(ang), np.sin(ang), 0.0]))
    target_points.append(
        True_center + True_radius * np.array([np.cos(ang), np.sin(ang), 0.0]) + [0.0, 0.0, True_height])
target_points = np.array(target_points)

# 时间范围
t_start, t_end, dt = 0.0, 100.0, 0.1
t_range = np.arange(t_start, t_end + dt, dt)


def line_sphere_intersect(p1, p2, center, radius):
    """判断线段与球体是否相交"""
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


def rad2deg_0_360(rad):
    """弧度转0~360度"""
    deg = rad * 180 / np.pi
    return round(deg if deg >= 0 else deg + 360, 2)


def calc_single_smoke_eff_time(fy_name, t_release, t_delay, angle, speed, target_missiles):
    """计算单枚烟幕弹的有效干扰时长"""
    if not target_missiles:
        return 0.0

    total_eff = 0.0
    t_expl = t_release + t_delay
    e_FY = np.array([np.cos(angle), np.sin(angle), 0.0])

    r_S = (FY_positions[fy_name] + speed * t_release * e_FY +
           t_delay * speed * e_FY - 0.5 * G * t_delay ** 2 * np.array([0.0, 0.0, 1.0]))

    for t in t_range:
        if t_expl <= t <= t_expl + smoke_time:
            for m_name in target_missiles:
                m_pos = M_positions[m_name]
                m_dir = M_directions[m_name]
                r_M_t = m_pos + M_speed * t * m_dir
                cloud_center = r_S - smoke_downspeed * (t - t_expl) * np.array([0.0, 0.0, 1.0])

                all_covered = True
                for point in target_points:
                    if not line_sphere_intersect(r_M_t, point, cloud_center, smoke_radius):
                        all_covered = False
                        break
                if all_covered:
                    total_eff += dt

    return round(total_eff, 4)


# 评估函数
def evaluate_individual(ind):
    # 解析5架无人机的参数（40变量=5×8）
    uav_params = np.array(ind).reshape(len(fy_names_list), 8)

    total_effective_time = 0.0

    # 遍历每架无人机
    for fy_idx, fy_name in enumerate(fy_names_list):
        target_missiles = CUSTOM_ASSIGNMENT[fy_name]
        if not target_missiles:
            continue

        # 提取参数
        angle = uav_params[fy_idx, 0]
        speed = uav_params[fy_idx, 1]

        # 计算3枚烟幕弹的有效时长
        for k in range(3):
            t_release = uav_params[fy_idx, 2 + k * 2]
            t_delay = uav_params[fy_idx, 3 + k * 2]
            eff_time = calc_single_smoke_eff_time(fy_name, t_release, t_delay, angle, speed, target_missiles)
            total_effective_time += eff_time

    return total_effective_time,


def decode_results(ind):
    # 构建最终匹配字典
    final_assignment = CUSTOM_ASSIGNMENT.copy()

    # 解析无人机参数
    uav_params = np.array(ind).reshape(len(fy_names_list), 8)
    params_dict = {}
    for fy_idx, fy_name in enumerate(fy_names_list):
        angle = uav_params[fy_idx, 0]
        speed = round(uav_params[fy_idx, 1], 2)
        grenades = []
        for k in range(3):
            t_release = round(uav_params[fy_idx, 2 + k * 2], 4)
            t_delay = round(uav_params[fy_idx, 3 + k * 2], 4)
            grenades.append({'t_release': t_release, 't_delay': t_delay})

        is_active = len(final_assignment[fy_name]) > 0
        params_dict[fy_name] = {
            'angle': angle,
            'speed': speed,
            'grenades': grenades,
            'targets': final_assignment[fy_name],
            'is_active': is_active
        }

    # 计算投放点和起爆
    release_points = {}
    explosion_points = {}
    for fy_name, data in params_dict.items():
        if not data['is_active']:
            release_points[fy_name] = [np.round(FY_positions[fy_name], 2)] * 3
            explosion_points[fy_name] = [np.round(FY_positions[fy_name], 2)] * 3
            continue

        angle = data['angle']
        speed = data['speed']
        e_FY = np.array([np.cos(angle), np.sin(angle), 0.0])
        release_points[fy_name] = []
        explosion_points[fy_name] = []

        for grenade in data['grenades']:
            t_release = grenade['t_release']
            t_delay = grenade['t_delay']
            r_rel = FY_positions[fy_name] + speed * t_release * e_FY
            r_expl = r_rel + t_delay * speed * e_FY - 0.5 * G * t_delay ** 2 * np.array([0.0, 0.0, 1.0])
            release_points[fy_name].append(np.round(r_rel, 2))
            explosion_points[fy_name].append(np.round(r_expl, 2))

    return final_assignment, params_dict, release_points, explosion_points


# 遗传算法参数配置
BOUND_LOW = [0] * 40
BOUND_UP = [0] * 40

for fy_idx in range(len(fy_names_list)):
    base_idx = fy_idx * 8
    # 方向角（弧度）
    BOUND_LOW[base_idx], BOUND_UP[base_idx] = 0, 2 * np.pi
    # 飞行速度（m/s）
    BOUND_LOW[base_idx + 1], BOUND_UP[base_idx + 1] = 70, 140
    # 第1枚弹
    BOUND_LOW[base_idx + 2], BOUND_UP[base_idx + 2] = 0.1, 30.0
    BOUND_LOW[base_idx + 3], BOUND_UP[base_idx + 3] = 0.1, 15.0
    # 第2枚弹（投放时间≥第1枚+1s）
    BOUND_LOW[base_idx + 4] = BOUND_LOW[base_idx + 2] + 1.0
    BOUND_UP[base_idx + 4] = BOUND_UP[base_idx + 2]
    BOUND_LOW[base_idx + 5], BOUND_UP[base_idx + 5] = 0.1, 15.0
    # 第3枚弹（投放时间≥第2枚+1s）
    BOUND_LOW[base_idx + 6] = BOUND_LOW[base_idx + 4] + 1.0
    BOUND_UP[base_idx + 6] = BOUND_UP[base_idx + 4]
    BOUND_LOW[base_idx + 7], BOUND_UP[base_idx + 7] = 0.1, 15.0

# 注册DEAP组件
creator.create("FitnessMax", base.Fitness, weights=(1.0,))
creator.create("Individual", list, fitness=creator.FitnessMax)

toolbox = base.Toolbox()
# 注册40个连续变量
for i in range(40):
    toolbox.register(f"attr_{i}", np.random.uniform, BOUND_LOW[i], BOUND_UP[i])

# 构建个体和种群
toolbox.register("individual", tools.initCycle, creator.Individual,
                 [getattr(toolbox, f"attr_{j}") for j in range(40)], n=1)
toolbox.register("population", tools.initRepeat, list, toolbox.individual)

# 遗传操作
toolbox.register("evaluate", evaluate_individual)
toolbox.register("mate", tools.cxSimulatedBinaryBounded, eta=20.0, low=BOUND_LOW, up=BOUND_UP)
toolbox.register("mutate", tools.mutPolynomialBounded, low=BOUND_LOW, up=BOUND_UP, eta=20.0, indpb=0.1)
toolbox.register("select", tools.selTournament, tournsize=3)


# 主函数
def main():
    # 遗传算法参数
    pop_size = 1000
    n_gen = 200
    cxpb = 0.75
    mutpb = 0.25

    # 初始化种群
    pop = toolbox.population(n=pop_size)
    hof = tools.HallOfFame(1)
    stats = tools.Statistics(lambda ind: ind.fitness.values)
    stats.register("avg", np.mean)
    stats.register("max", np.max)

    # 运行遗传算法
    print(f"匹配规则：{CUSTOM_ASSIGNMENT}")
    algorithms.eaSimple(pop, toolbox, cxpb=cxpb, mutpb=mutpb, ngen=n_gen,
                        stats=stats, halloffame=hof, verbose=True)

    best_ind = hof[0]
    best_total_time = round(best_ind.fitness.values[0], 4)
    final_assignment, params_dict, release_points, explosion_points = decode_results(best_ind)

    # 计算每枚烟幕弹的有效时长
    smoke_eff_times = {}
    for fy_name, data in params_dict.items():
        if not data['is_active']:
            smoke_eff_times[fy_name] = [0.0, 0.0, 0.0]
            continue
        smoke_eff_times[fy_name] = [
            calc_single_smoke_eff_time(
                fy_name, g['t_release'], g['t_delay'],
                data['angle'], data['speed'], data['targets']
            ) for g in data['grenades']
        ]

    # 构建表格数据
    results = {
        "无人机编号": [],
        "无人机运动方向 (deg)": [],
        "无人机运动速度 (m/s)": [],
        "烟幕干扰弹编号": [],
        "烟幕干扰弹投放点的x坐标 (m)": [],
        "烟幕干扰弹投放点的y坐标 (m)": [],
        "烟幕干扰弹投放点的z坐标 (m)": [],
        "烟幕干扰弹起爆点的x坐标 (m)": [],
        "烟幕干扰弹起爆点的y坐标 (m)": [],
        "烟幕干扰弹起爆点的z坐标 (m)": [],
        "有效干扰时长 (s)": [],
        "干扰的导弹编号": []
    }

    for fy_name in fy_names_list:
        data = params_dict[fy_name]
        for i in range(3):
            results["无人机编号"].append(fy_name)
            results["无人机运动方向 (deg)"].append(rad2deg_0_360(data['angle']) if data['is_active'] else "—")
            results["无人机运动速度 (m/s)"].append(data['speed'] if data['is_active'] else "—")
            results["烟幕干扰弹编号"].append(i + 1)

            # 投放点坐标（FY4显示初始位置）
            rel_point = release_points[fy_name][i]
            results["烟幕干扰弹投放点的x坐标 (m)"].append(rel_point[0])
            results["烟幕干扰弹投放点的y坐标 (m)"].append(rel_point[1])
            results["烟幕干扰弹投放点的z坐标 (m)"].append(rel_point[2])

            # 起爆点坐标（FY4显示初始位置）
            expl_point = explosion_points[fy_name][i]
            results["烟幕干扰弹起爆点的x坐标 (m)"].append(expl_point[0])
            results["烟幕干扰弹起爆点的y坐标 (m)"].append(expl_point[1])
            results["烟幕干扰弹起爆点的z坐标 (m)"].append(expl_point[2])

            # 有效时长和负责导弹
            results["有效干扰时长 (s)"].append(smoke_eff_times[fy_name][i])
            results["干扰的导弹编号"].append(",".join(data['targets']) if data['is_active'] else "无")

    # 添加表格备注
    df_main = pd.DataFrame(results)
    note_row = {col: "" for col in results.keys()}
    note_row["无人机编号"] = "注：FY4不参与干扰任务；角度以x轴为正向，逆时针为正（0~360度）。"
    df_main = pd.concat([df_main, pd.DataFrame([note_row])], ignore_index=True)

    # 保存Excel
    with pd.ExcelWriter("result3_fy4_inactive.xlsx", engine="openpyxl") as writer:
        df_main.to_excel(writer, sheet_name="主要结果", index=False)
        worksheet = writer.sheets["主要结果"]
        for i, col in enumerate(worksheet.columns):
            max_length = max(len(str(cell.value)) for cell in col)
            worksheet.column_dimensions[get_column_letter(i + 1)].width = max_length + 2

    print("\n=== 最终结果汇总 ===")
    print("1. 无人机-导弹匹配关系：")
    for fy_name, targets in final_assignment.items():
        status = "参与干扰" if targets else "不作用"
        print(f"   {fy_name} → {targets}（{status}）")
    print(f"\n2. 总有效遮蔽时长：{best_total_time:.4f} 秒")
    print("\n3. Excel文件已保存：result3_fy4_inactive.xlsx")


if __name__ == "__main__":
    main()
