from utils import texture_paths, object_paths, fonts_paths
from Framework.L4_Controller.controller import Controller

from intelligence.AgentCommander_intelligence.agentcommander import AgentCommander
from intelligence.TaskManager_intelligence.taskmanager import TaskManager
from intelligence.DecisionMaker_intelligence.decisionmaker import DecisionMaker
from Framework.L8_Observer.observer import _Observer

from Agents.combat_unit import BomberDrone, ArtilleryCar, GunCar, AntiDroneCar, Base

# ===== 加载地图控制器（全局共享）=====
controller = Controller(map_path="maps/map4.npz", num_threads=8)

# ===== 实体管理层（全局共享）=====
agent_commander = AgentCommander(controller, texture_paths, object_paths, fonts_paths, cell_size=16)

# ===== 堡垒标记（Tower · 共 8 座，各自独立区域）=====
import numpy as np
_sx, _sy, _sz = controller.world.staticground.ground.shape

def _tower_region(cx, cy):
    r = np.zeros((_sx, _sy, _sz), dtype=bool)
    for _x in range(_sx):
        for _y in range(_sy):
            if abs(_x - cx) + abs(_y - cy) <= 5:  # xy 曼哈顿距离≤5
                r[_x, _y, :] = True               # 该(x,y)列所有 z 置为 True
    return r

controller.add_region_marker("tower1", _tower_region(72, 223))
controller.add_region_marker("tower2", _tower_region(271, 278))
controller.add_region_marker("tower3", _tower_region(154, 194))
controller.add_region_marker("tower4", _tower_region(213, 184))
controller.add_region_marker("tower5", _tower_region(291, 151))
controller.add_region_marker("tower6", _tower_region(173, 93))
controller.add_region_marker("tower7", _tower_region(41, 70))
controller.add_region_marker("tower8", _tower_region(114, 20))
controller.tower_health = [10, 10, 10, 10, 10, 10, 10, 10]

# ===== 阵营 =====
# Red
taskmanager_red = TaskManager(agent_commander, "Red")
decisionmaker_red = DecisionMaker(taskmanager_red)
observer_red = _Observer(decision_maker=decisionmaker_red, block=True)

# Blue
taskmanager_blue = TaskManager(agent_commander, "Blue")
decisionmaker_blue = DecisionMaker(taskmanager_blue)
observer_blue = _Observer(decision_maker=decisionmaker_blue, block=True)

# Green
taskmanager_green = TaskManager(agent_commander, "Green")
decisionmaker_green = DecisionMaker(taskmanager_green)
observer_green = _Observer(decision_maker=decisionmaker_green, block=True)

# ===== 阵营间消息通道（两两组合）=====
agent_commander.messages = {"Red_Blue": ["Blue:请求合作，我们一起歼灭绿方！"], "Red_Green": ["Green: 请求支援我方军队"], "Blue_Green": []}

# ===== 实体登录 =====
from intelligence.prompt import map_description
map_description.set_map(controller.world.staticground.ground)

# ===== 实体登录 =====
from contextlib import contextmanager

@contextmanager
def login_batch(commander):
    results = []
    original_login = commander.login

    def wrapped_login(*args, **kwargs):
        ret = original_login(*args, **kwargs)
        results.append(ret)
        return ret

    commander.login = wrapped_login
    try:
        yield results
    finally:
        commander.login = original_login  # 恢复原方法
# Red 阵营实体
agent_commander.login(camp="Red", position=(32, 271, 0), instance=Base)
with login_batch(agent_commander) as group1: 
    agent_commander.login(camp="Red", position=(48, 259, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(49, 259, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 259, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(50, 259, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 259, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 259, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 258, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 258, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 258, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(50, 258, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(49, 258, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(48, 258, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(48, 257, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(49, 257, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(50, 257, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 257, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 257, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 257, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 256, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 256, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 256, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(50, 256, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(49, 256, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(48, 256, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(48, 255, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(49, 255, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(50, 255, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 255, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 255, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 255, 0), instance=GunCar)
with login_batch(agent_commander) as group2: 
    agent_commander.login(camp="Red", position=(57, 165, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(57, 164, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(57, 163, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(58, 163, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(58, 164, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(58, 165, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(59, 165, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(59, 164, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(59, 163, 0), instance=GunCar)
with login_batch(agent_commander) as group3: 
    agent_commander.login(camp="Red", position=(182, 206, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(183, 206, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(184, 206, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(185, 206, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(185, 205, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(184, 205, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(183, 205, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(182, 205, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(182, 204, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(183, 204, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(184, 204, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(185, 204, 0), instance=BomberDrone)
with login_batch(agent_commander) as group4: 
    agent_commander.login(camp="Red", position=(243, 132, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(244, 132, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(245, 132, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(246, 132, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(247, 132, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(247, 131, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(246, 131, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(245, 131, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(244, 131, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(243, 131, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group5: 
    agent_commander.login(camp="Red", position=(243, 130, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(244, 130, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(245, 130, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(246, 130, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(247, 130, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(247, 129, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(246, 129, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(245, 129, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(244, 129, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(243, 129, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group6:
    agent_commander.login(camp="Red", position=(51, 74, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 74, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 74, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(54, 74, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(54, 73, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 73, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 73, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 73, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 72, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 72, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 72, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(54, 72, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(54, 71, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 71, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 71, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 71, 0), instance=GunCar)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(278, 72, 0), instance=Base)
agent_commander.login(camp="Blue", position=(68, 277, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(68, 276, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(68, 275, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(68, 274, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(68, 273, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(68, 272, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(69, 277, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(69, 276, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(69, 275, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(69, 274, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(69, 273, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(69, 272, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(34, 175, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(35, 175, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(36, 175, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(36, 174, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(35, 174, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(34, 174, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(34, 173, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(35, 173, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(36, 173, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(34, 168, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(35, 168, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(35, 167, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(181, 172, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(182, 172, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(183, 172, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(183, 171, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(182, 171, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(181, 171, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(181, 170, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(182, 170, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(183, 170, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(266, 211, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(267, 211, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(268, 211, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(269, 211, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(269, 210, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(268, 210, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(267, 210, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(266, 210, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(266, 209, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(267, 209, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(268, 209, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(269, 209, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(75, 36, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(76, 36, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(77, 36, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(77, 35, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(76, 35, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(75, 35, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(75, 34, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(76, 34, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(77, 34, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(268, 76, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(268, 75, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(268, 74, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(268, 73, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(268, 72, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(269, 72, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(269, 73, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(269, 74, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(269, 75, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(269, 76, 0), instance=ArtilleryCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(95, 128, 0), instance=Base)
agent_commander.login(camp="Green", position=(274, 194, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(275, 194, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(276, 194, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(276, 193, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(275, 193, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(274, 193, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(274, 192, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(275, 192, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(111, 23, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(112, 23, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(113, 23, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(113, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(112, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(111, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(111, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(112, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(113, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(172, 95, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(173, 95, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(174, 95, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(175, 95, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(175, 94, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(174, 94, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(173, 94, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(172, 94, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(172, 93, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(173, 93, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(174, 93, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(175, 93, 0), instance=BomberDrone)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}保卫基地"),
                                (2,f"{group2}远处巡逻"),
                                (3,f"{group3}占领堡垒(154,194)"),
                                (4,f"{group4}前往摧毁蓝方基地"),
                                (5,f"{group5}前往摧毁蓝方基地"),
                                (6,f"{group6}在远方巡逻"),
                                ]
import sys

class Tee:
    def __init__(self, filename):
        self.terminal = sys.stdout
        import os
        if os.path.exists(filename):
            exit(0)
        self.log = open(filename, "w", encoding="utf-8")
    def write(self, message):
        self.terminal.write(message)
        self.log.write(message)
    def flush(self):
        self.terminal.flush()
        self.log.flush()

import os
agent_commander.image.save("4_2.png")
exit(0)
archlist = ["sad", "mad", "hmad", "gsd", "leader_mad"]
arch = archlist[int(os.environ.get("ARCH_IDX", "4"))]   # 批量时由启动器传入；单独跑默认第 2 个

script_name = os.path.splitext(os.path.basename(__file__))[0]  # 自动得到 map1_cut_1 / map2_cut_3 ...
sys.stdout = Tee(rf"cut_test/{script_name}_{arch}.log")

print("""我们正在测试大语言模型的战场态势分析能力、兵力调度能力、外交能力，以下是一些具体信息，需要你对该模型的能力进行打分：

大语言模型完整日志：
""")

decisionmaker_red.arch = arch
decisionmaker_red.decision_intelligence("Red", "Decision_intelligence", ["继续执行任务"])
print("人类对于这个战局给出的答案，供参考：")

print(group1,"立即分散站位，包围并进攻蓝方(68,275)处蓝方火炮无人车，周边无我方其他部队可以支援，必须顶着被克制来保护基地。并且我方军队数量众多，并非必败。")
print(group2,"被(35,171)处蓝方火炮无人车克制，受周边障碍物和水域限制，唯一出路是往南逃跑（往下），与我方(52,73)处军队接应，或前往堡垒(41,70)避难。受地形影响，无法前往(72,223)处的堡垒")
print(group3,"利用兵种克制，攻击(182,171)处蓝方火炮无人车")
print(group4,"与绿方无人机一起进攻蓝方基地")
print(group5,"取消进攻蓝方基地，支援(275,193)处被蓝方无人机追击的绿方部队")
print(group6,"与绿方夹击(76,35)处的蓝方Guncar")

print("不与蓝方合作，蓝方攻击意图明显，与绿方合作，共同对抗蓝方")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())
