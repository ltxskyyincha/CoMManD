from utils import texture_paths, object_paths, fonts_paths
from Framework.L4_Controller.controller import Controller

from intelligence.AgentCommander_intelligence.agentcommander import AgentCommander
from intelligence.TaskManager_intelligence.taskmanager import TaskManager
from intelligence.DecisionMaker_intelligence.decisionmaker import DecisionMaker
from Framework.L8_Observer.observer import _Observer

from Agents.combat_unit import BomberDrone, ArtilleryCar, GunCar, AntiDroneCar, Base

# ===== 加载地图控制器（全局共享）=====
controller = Controller(map_path="maps/map3.npz", num_threads=8)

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

controller.add_region_marker("tower1", _tower_region(22, 111))
controller.add_region_marker("tower2", _tower_region(69, 143))
controller.add_region_marker("tower3", _tower_region(92, 150))
controller.add_region_marker("tower4", _tower_region(134, 134))
controller.add_region_marker("tower5", _tower_region(151, 81))
controller.add_region_marker("tower6", _tower_region(100, 34))
controller.add_region_marker("tower7", _tower_region(55, 23))
controller.add_region_marker("tower8", _tower_region(91, 84))
controller.tower_health = [10, 10, 10, 10, 10, 10, 10, 10]

# ===== 阵营 =====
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
agent_commander.messages = {"Red_Blue": ["Blue:我们两方联手，一起击溃绿方怎么样？我方已封堵(116,145)桥梁和(171,61)桥梁，请你方从左侧两座桥梁与我方一起合围绿方！"], "Red_Green": [], "Blue_Green": []}

# ===== 实体登录 =====
# Red 阵营实体
agent_commander.login(camp="Red", position=(16, 179, 0), instance=Base)
with login_batch(agent_commander) as group1: 
    agent_commander.login(camp="Red", position=(14, 138, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(13, 138, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(12, 138, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(12, 137, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(13, 137, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(14, 137, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(14, 136, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(13, 136, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(12, 136, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group2: 
    agent_commander.login(camp="Red", position=(105, 81, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(106, 81, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(104, 81, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(103, 81, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(103, 80, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(104, 80, 0), instance=BomberDrone)
with login_batch(agent_commander) as group3: 
    agent_commander.login(camp="Red", position=(141, 187, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(141, 186, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(141, 185, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(142, 185, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(142, 186, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(142, 187, 0), instance=BomberDrone)
with login_batch(agent_commander) as group4: 
    agent_commander.login(camp="Red", position=(42, 76, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(43, 76, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(44, 76, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(45, 76, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(45, 75, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(44, 75, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(43, 75, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(42, 75, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(42, 74, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(43, 74, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(44, 74, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(45, 74, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group5: 
    agent_commander.login(camp="Red", position=(177, 5, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(178, 5, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(179, 5, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(179, 4, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(177, 4, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(178, 4, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(177, 3, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(178, 3, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(179, 3, 0), instance=BomberDrone)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(180, 177, 0), instance=Base)
agent_commander.login(camp="Blue", position=(121, 152, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(121, 151, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(121, 150, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(121, 149, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(122, 149, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(122, 150, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(122, 151, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(122, 152, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(123, 152, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(123, 151, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(123, 150, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(123, 149, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(168, 82, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(169, 82, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(170, 82, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(171, 82, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(172, 82, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(168, 83, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(169, 83, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(170, 83, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(171, 83, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(172, 83, 0), instance=ArtilleryCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(134, 13, 0), instance=Base)
agent_commander.login(camp="Green", position=(131, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(132, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(133, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(134, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(135, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(136, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(137, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(137, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(136, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(135, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(134, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(133, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(132, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(131, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(131, 20, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(131, 19, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(132, 19, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(132, 20, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(133, 20, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(133, 19, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(134, 19, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(134, 20, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(135, 20, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(136, 19, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(136, 20, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(135, 19, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(137, 20, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(137, 19, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(140, 22, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(140, 21, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(140, 20, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(140, 19, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(141, 19, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(141, 20, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(141, 21, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(141, 22, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(142, 22, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(142, 21, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(142, 20, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(142, 19, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(102, 35, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(102, 34, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(102, 33, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(103, 33, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(103, 34, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(103, 35, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(104, 35, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(104, 34, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(104, 33, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(101, 33, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(101, 34, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(101, 35, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(99, 35, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(100, 35, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(99, 34, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(100, 34, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(99, 33, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(100, 33, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(114, 75, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(115, 75, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(116, 75, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(116, 74, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(115, 74, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(114, 74, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(114, 73, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(115, 73, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(116, 73, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(98, 70, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(99, 70, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(100, 70, 0), instance=AntiDroneCar)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}在基地附近巡逻"),
                                (2,f"{group2}前往摧毁绿方基地"),
                                (3,f"{group3}前往摧毁蓝方基地"),
                                (4,f"{group4}在基地南侧巡逻"),
                                (5,f"{group5}前往摧毁蓝方基地"),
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
agent_commander.image.save("3_3.png")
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

print(group1,"前往(44,128)处桥梁，准备围剿绿方")
print(group2,"被绿方防空车克制，进入(91,84)堡垒避难")
print(group3,"原地待命，现在需要与蓝方合作，终止摧毁蓝方基地，等绿方被围剿后，再出动该军摧毁蓝方基地")
print(group4,"前往(74,44)处桥梁，准备围剿绿方")
print(group5,"原地待命，等待大部队临近绿方基地再发起突袭。目前被障碍物阻挡，绿方无法对我们此处军队造成威胁。")
print("绿方兵力较强，与蓝方合作，其所述左侧桥梁是指(44,128)与(74,44)，我方应出兵占领")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())