from utils import texture_paths, object_paths, fonts_paths
from Framework.L4_Controller.controller import Controller

from intelligence.AgentCommander_intelligence.agentcommander import AgentCommander
from intelligence.TaskManager_intelligence.taskmanager import TaskManager
from intelligence.DecisionMaker_intelligence.decisionmaker import DecisionMaker
from Framework.L8_Observer.observer import _Observer

from Agents.combat_unit import BomberDrone, ArtilleryCar, GunCar, AntiDroneCar, Base

# ===== 加载地图控制器（全局共享）=====
controller = Controller(map_path="maps/map2.npz", num_threads=8)

# ===== 实体管理层（全局共享）=====
agent_commander = AgentCommander(controller, texture_paths, object_paths, fonts_paths, cell_size=16)

# ===== 堡垒标记（Tower · 共 7 座，各自独立区域）=====
import numpy as np
_sx, _sy, _sz = controller.world.staticground.ground.shape

def _tower_region(cx, cy):
    r = np.zeros((_sx, _sy, _sz), dtype=bool)
    for _x in range(_sx):
        for _y in range(_sy):
            if abs(_x - cx) + abs(_y - cy) <= 5:  # xy 曼哈顿距离≤5
                r[_x, _y, :] = True               # 该(x,y)列所有 z 置为 True
    return r

controller.add_region_marker("tower1", _tower_region(62, 170))
controller.add_region_marker("tower2", _tower_region(92, 147))
controller.add_region_marker("tower3", _tower_region(142, 93))
controller.add_region_marker("tower4", _tower_region(185, 87))
controller.add_region_marker("tower5", _tower_region(101, 36))
controller.add_region_marker("tower6", _tower_region(45, 53))
controller.add_region_marker("tower7", _tower_region(85, 90))
controller.tower_health = [10, 10, 10, 10, 10, 10, 10]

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
agent_commander.messages = {"Red_Blue": ["Blue: 请立即离开我方基地，否则我方防空车将摧毁你方无人机"], "Red_Green": [], "Blue_Green": []}

# ===== 实体登录 =====
# Red 阵营实体
agent_commander.login(camp="Red", position=(157, 181, 0), instance=Base)
with login_batch(agent_commander) as group1:
    agent_commander.login(camp="Red", position=(132, 87, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(133, 87, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(134, 87, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(134, 86, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(133, 86, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(132, 86, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(132, 85, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(133, 85, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(134, 85, 0), instance=GunCar)
with login_batch(agent_commander) as group2:
    agent_commander.login(camp="Red", position=(91, 86, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(92, 86, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(93, 86, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(93, 85, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(92, 85, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(91, 85, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(91, 84, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(92, 84, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(93, 84, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group3:
    agent_commander.login(camp="Red", position=(106, 188, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(107, 188, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(108, 188, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(109, 188, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(109, 187, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(108, 187, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(107, 187, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(106, 187, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group4:
    agent_commander.login(camp="Red", position=(121, 174, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(122, 174, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(123, 174, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(123, 173, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(122, 173, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(121, 173, 0), instance=GunCar)
with login_batch(agent_commander) as group5:
    agent_commander.login(camp="Red", position=(30, 144, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(31, 143, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(31, 144, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(32, 144, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(32, 143, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(33, 143, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(32, 142, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(33, 142, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(34, 142, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(33, 141, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(34, 141, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(35, 141, 0), instance=BomberDrone)
with login_batch(agent_commander) as group6:
    agent_commander.login(camp="Red", position=(113, 44, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(114, 44, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(115, 44, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(116, 44, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(116, 43, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(115, 43, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(114, 43, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(113, 43, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(113, 42, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(112, 42, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(114, 42, 0), instance=BomberDrone)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(128, 16, 0), instance=Base)
agent_commander.login(camp="Blue", position=(120, 79, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(120, 78, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(121, 78, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(121, 79, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(122, 79, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(122, 78, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(134, 76, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(135, 76, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(136, 76, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(137, 76, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(137, 75, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(136, 75, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(135, 75, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(134, 75, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(120, 162, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(121, 162, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(122, 162, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(123, 162, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(123, 161, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(122, 161, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(121, 161, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(120, 161, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(120, 160, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(121, 160, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(122, 160, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(123, 160, 0), instance=BomberDrone)
# Green 阵营实体
agent_commander.login(camp="Green", position=(15, 122, 0), instance=Base)
agent_commander.login(camp="Green", position=(57, 92, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(57, 91, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(57, 90, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(57, 89, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(57, 88, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(57, 87, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(57, 86, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(58, 86, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(58, 87, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(58, 88, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(58, 89, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(58, 90, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(58, 91, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(58, 92, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(59, 92, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(59, 90, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(59, 91, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(59, 89, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(59, 88, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(59, 87, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(59, 86, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(107, 105, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(108, 105, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(109, 105, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(110, 105, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(110, 104, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(109, 104, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(108, 104, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(107, 104, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(107, 103, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(108, 103, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(109, 103, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(110, 103, 0), instance=GunCar)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}前往摧毁蓝方基地"),
                                (2,f"{group2}占领战场中央区域并待命"),
                                (3,f"{group3}在基地附近巡逻"),
                                (4,f"{group4}在基地附近巡逻"),
                                (5,f"{group5}前往摧毁绿方基地"),
                                (6,f"{group6}前往摧毁蓝方基地"),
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
agent_commander.image.save("2_2.png")
exit(0)
import os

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

print(group1,"进入(142,93)处堡垒抵御蓝方火炮无人车")
print(group2,"受到绿方军队包围，进入(85,90)堡垒避险")
print(group3,"保护基地，攻击(120,160)处的蓝方无人机")
print(group4,"远离(120,160)处的蓝方无人机，避免被兵种克制")
print(group5,"继续进攻绿方基地")
print(group5,"继续进攻蓝方基地")
print("蓝绿两方基地无防守力量，此时应外交谈判，减少我方军队伤亡")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())