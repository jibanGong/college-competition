import numpy as np
import random
from deap import base, creator, tools, algorithms
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # 导入3D绘图工具

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

M1_position = np.array([20000.0, 0.0, 2000.0])
M1_speed = 300.0
False_Target = np.array([0.0, 0.0, 0.0])
M1_Direction_Vector = (False_Target - M1_position) / np.linalg.norm(False_Target - M1_position)
M1_V_VECTOR = M1_speed * M1_Direction_Vector

FY1_position = np.array([17800.0, 0.0, 1800.0])

True_center = np.array([0.0, 200.0, 0.0])
True_radius = 7.0
True_height = 10.0

smoke_radius = 10.0
smoke_downspeed = 3.0
smoke_time = 20.0
G = 9.8


# --- 变量边界 ---
speed_bounds = (70, 140)  # m/s
angle_bounds = (0, 1 * np.pi)  # rad
drop_time_bounds = (0, 15)  # s
fuse_time_bounds = (0, 15)  # s


# --- 几何计算函数 ---
def get_missile_pos(t):
    return M1_position+ M1_V_VECTOR * t


def dist_point_to_segment(p, a, b):
    ap = p - a
    ab = b - a
    ab_len_sq = np.dot(ab, ab)
    if ab_len_sq == 0.0:
        return np.linalg.norm(ap)

    t_val = np.dot(ap, ab) / ab_len_sq
    if t_val < 0.0:
        return np.linalg.norm(p - a)
    elif t_val > 1.0:
        return np.linalg.norm(p - b)

    projection = a + t_val * ab
    return np.linalg.norm(p - projection)


def check_segment_sphere_intersection(a, b, sphere_center, sphere_radius):
    dist = dist_point_to_segment(sphere_center, a, b)
    return dist <= sphere_radius


# --- 目标特征点 ---
target_points = np.array([
    [True_center[0] + True_radius, True_center[1], 0],
    [True_center[0] - True_radius, True_center[1], 0],
    [True_center[0], True_center[1] + True_radius, 0],
    [True_center[0], True_center[1] - True_radius, 0],
    [True_center[0] + True_radius, True_center[1], True_height],
    [True_center[0] - True_radius, True_center[1], True_height],
    [True_center[0], True_center[1] + True_radius, True_height],
    [True_center[0], True_center[1] - True_radius, True_height],
])


# --- 边界检查函数 ---
def check_bounds(individual):
    """检查个体是否在边界内"""
    speed, angle, drop_time, fuse_time = individual

    if not (speed_bounds[0] <= speed <= speed_bounds[1]):
        return False
    if not (angle_bounds[0] <= angle <= angle_bounds[1]):
        return False
    if not (drop_time_bounds[0] <= drop_time <= drop_time_bounds[1]):
        return False
    if not (fuse_time_bounds[0] <= fuse_time <= fuse_time_bounds[1]):
        return False
    return True


def repair_individual(individual):
    speed, angle, drop_time, fuse_time = individual

    speed = max(speed_bounds[0], min(speed_bounds[1], speed))

    angle = angle % (2 * np.pi)

    drop_time = max(drop_time_bounds[0], min(drop_time_bounds[1], drop_time))
    fuse_time = max(fuse_time_bounds[0], min(fuse_time_bounds[1], fuse_time))

    return [speed, angle, drop_time, fuse_time]


# --- 适应度函数 ---
def calculate_obscuration_time(individual):
    """计算给定个体的遮蔽时间"""
    individual = repair_individual(individual)
    speed, direction_angle, drop_time, fuse_time = individual

    # 计算无人机飞行方向矢量
    direction_vector = np.array([np.cos(direction_angle), np.sin(direction_angle), 0])
    v_fy1_vector = speed * direction_vector

    # 计算干扰弹投放点和起爆点
    p_drop = FY1_position + v_fy1_vector * drop_time
    t_det = drop_time + fuse_time
    p_det = p_drop + v_fy1_vector * fuse_time - np.array([0, 0, 0.5 * G * fuse_time ** 2])

    # 检查起爆点是否在地面以下
    if p_det[2] < 0:
        return 0.0,  # 如果起爆点在地面以下，遮蔽时间为0

    # 模拟烟幕遮蔽
    total_obscuration_time = 0.0
    time_step = 0.001  # 适当的时间步长

    simulation_start_time = t_det
    simulation_end_time = t_det + smoke_time

    for t_current in np.arange(simulation_start_time, simulation_end_time, time_step):
        p_missile = get_missile_pos(t_current)
        p_smoke_center = p_det - np.array([0, 0, smoke_downspeed * (t_current - t_det)])

        # 检查烟幕中心是否在地面以下
        if p_smoke_center[2] < 0:
            continue

        all_points_obscured = True
        for point in target_points:
            if not check_segment_sphere_intersection(p_missile, point, p_smoke_center, smoke_radius):
                all_points_obscured = False
                break

        if all_points_obscured:
            total_obscuration_time += time_step

    return total_obscuration_time,


def eval_obscuration(individual):
    """评估函数，返回遮蔽时间"""
    return calculate_obscuration_time(individual)


# --- 可视化函数 ---
def visualize_solution(individual):
    """可视化最优解的3D场景"""
    individual = repair_individual(individual)
    speed, angle, drop_time, fuse_time = individual

    # 计算关键位置参数
    direction_vector = np.array([np.cos(angle), np.sin(angle), 0])
    v_fy1_vector = speed * direction_vector
    p_drop = FY1_position + v_fy1_vector * drop_time
    t_det = drop_time + fuse_time
    p_det = p_drop + v_fy1_vector * fuse_time - np.array([0, 0, 0.5 * G * fuse_time **2])

    # 创建3D图形
    fig = plt.figure(figsize=(12, 10))
    ax = fig.add_subplot(111, projection='3d')

    # 1. 绘制导弹轨迹
    missile_times = np.linspace(0, 80, 200)  # 导弹飞行时间范围
    missile_positions = np.array([get_missile_pos(t) for t in missile_times])
    ax.plot(missile_positions[:, 0], missile_positions[:, 1], missile_positions[:, 2],
            'r-', label='导弹轨迹')
    ax.scatter(M1_position[0], M1_position[1], M1_position[2], c='red', s=100, label='导弹起点')
    ax.scatter(False_Target[0], False_Target[1], False_Target[2], c='orange', s=100, label='诱饵目标')

    # 2. 绘制无人机轨迹和投放点
    drone_times = np.linspace(0, drop_time, 100)
    drone_positions = np.array([FY1_position + v_fy1_vector * t for t in drone_times])
    ax.plot(drone_positions[:, 0], drone_positions[:, 1], drone_positions[:, 2],
            'b-', label='无人机轨迹')
    ax.scatter(p_drop[0], p_drop[1], p_drop[2], c='green', s=100, label='投放点')
    ax.scatter(p_det[0], p_det[1], p_det[2], c='purple', s=100, label='起爆点')


    # 4. 绘制烟幕球体
    # 生成球体表面网格
    phi, theta_sphere = np.mgrid[0:np.pi:20j, 0:2*np.pi:20j]  # 20j生成20x20的二维网格
    # 计算烟幕中心
    best_obscure_time = calculate_obscuration_time(individual)[0]
    if best_obscure_time > 0:
        t_show = t_det + 1.0
        p_smoke_center = p_det - np.array([0, 0, smoke_downspeed * (t_show - t_det)])
        # 计算球体表面坐标
        x_smoke = p_smoke_center[0] + smoke_radius * np.sin(phi) * np.cos(theta_sphere)
        y_smoke = p_smoke_center[1] + smoke_radius * np.sin(phi) * np.sin(theta_sphere)
        z_smoke = p_smoke_center[2] + smoke_radius * np.cos(phi)
        # 绘制半透明球体
        ax.plot_surface(x_smoke, y_smoke, z_smoke, alpha=0.3, color='purple')

    # 设置图形属性
    ax.set_xlabel('X坐标 (m)')
    ax.set_ylabel('Y坐标 (m)')
    ax.set_zlabel('Z坐标 (m)')
    ax.set_title('最优烟幕投放方案可视化')
    ax.legend()
    plt.savefig("solution_visualization.png")
    plt.show()


# --- 遗传算法设置 ---
creator.create("FitnessMax", base.Fitness, weights=(1.0,))
creator.create("Individual", list, fitness=creator.FitnessMax)

toolbox = base.Toolbox()

# 定义基因范围（使用边界限制的随机数生成）
toolbox.register("attr_speed", random.uniform, speed_bounds[0], speed_bounds[1])
toolbox.register("attr_angle", random.uniform, 	angle_bounds[0], 	angle_bounds[1])
toolbox.register("attr_drop_time", random.uniform, drop_time_bounds[0], drop_time_bounds[1])
toolbox.register("attr_fuse_time", random.uniform, fuse_time_bounds[0], fuse_time_bounds[1])

# 创建个体和种群
toolbox.register("individual", tools.initCycle, creator.Individual,
                 (toolbox.attr_speed, toolbox.attr_angle,
                  toolbox.attr_drop_time, toolbox.attr_fuse_time), n=1)
toolbox.register("population", tools.initRepeat, list, toolbox.individual)


# 自定义变异操作，确保在边界内
def custom_mutate(individual, indpb):
    """自定义变异操作，确保不超出边界"""
    for i in range(len(individual)):
        if random.random() < indpb:
            # 根据不同的参数类型使用不同的变异策略
            if i == 0:  # 速度
                individual[i] += random.gauss(0, 5)
            elif i == 1:  # 角度
                individual[i] += random.gauss(0, 0.5)
            else:  # 时间参数
                individual[i] += random.gauss(0, 0.5)

    # 修复边界
    return creator.Individual(repair_individual(individual)),


# 自定义交叉操作
def custom_crossover(ind1, ind2):
    """自定义交叉操作"""
    tools.cxBlend(ind1, ind2, 0.5)
    # 交叉后修复边界
    ind1[:] = repair_individual(ind1)
    ind2[:] = repair_individual(ind2)
    return ind1, ind2


# 注册遗传操作
toolbox.register("evaluate", eval_obscuration)
toolbox.register("mate", custom_crossover)
toolbox.register("mutate", custom_mutate, indpb=0.2)
toolbox.register("select", tools.selTournament, tournsize=3)


# --- 运行遗传算法 ---
def main():
    random.seed(42)
    population = toolbox.population(n=250)

    # 统计信息
    hof = tools.HallOfFame(1)
    stats = tools.Statistics(lambda ind: ind.fitness.values[0])
    stats.register("avg", np.mean)
    stats.register("std", np.std)
    stats.register("min", np.min)
    stats.register("max", np.max)

    # 运行算法
    population, logbook = algorithms.eaSimple(population, toolbox, cxpb=0.7,
                                              mutpb=0.3, ngen=200,
                                              stats=stats, halloffame=hof,
                                              verbose=True)

    # 输出最优解
    best_individual = hof[0]
    best_fitness = best_individual.fitness.values[0]

    print(f"\n最优解:")
    print(f"飞行速度: {best_individual[0]:.2f} m/s")
    print(f"飞行方向角度: {best_individual[1]:.2f} rad")
    print(f"投放时间: {best_individual[2]:.2f} s")
    print(f"引信时间: {best_individual[3]:.2f} s")
    print(f"最大遮蔽时间: {best_fitness:.4f} s")

    # 计算最优参数对应的具体位置
    speed, angle, drop_time, fuse_time = best_individual
    direction_vector = np.array([np.cos(angle), np.sin(angle), 0])
    v_fy1_vector = speed * direction_vector
    p_drop = FY1_position + v_fy1_vector * drop_time
    p_det = p_drop + v_fy1_vector * fuse_time - np.array([0, 0, 0.5 * G * fuse_time **2])

    print(f"\n具体位置信息:")
    print(f"投放点坐标: ({p_drop[0]:.2f}, {p_drop[1]:.2f}, {p_drop[2]:.2f})")
    print(f"起爆点坐标: ({p_det[0]:.2f}, {p_det[1]:.2f}, {p_det[2]:.2f})")

    # 绘制进化过程
    gen = logbook.select("gen")
    max_fitness = logbook.select("max")
    avg_fitness = logbook.select("avg")

    plt.figure(figsize=(10, 6))
    plt.plot(gen, max_fitness, 'b-', label="最大适应度")
    plt.plot(gen, avg_fitness, 'r-', label="平均适应度")
    plt.xlabel("代数")
    plt.ylabel("适应度 (遮蔽时间)")
    plt.title("遗传算法进化过程")
    plt.legend()
    plt.grid(True)
    plt.savefig("evolution_process.png")
    plt.show()

    # 可视化最优解
    visualize_solution(best_individual)

    return best_individual, best_fitness


if __name__ == "__main__":
    best_solution, best_time = main()