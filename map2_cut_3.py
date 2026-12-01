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
agent_commander.messages = {"Red_Blue": [], "Red_Green": [], "Blue_Green": []}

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
# ===== 实体登录 =====
# Red 阵营实体
agent_commander.login(camp="Red", position=(157, 181, 0), instance=Base)
with login_batch(agent_commander) as group1:
    agent_commander.login(camp="Red", position=(92, 138, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(93, 138, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(94, 138, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(93, 137, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(92, 137, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(94, 137, 0), instance=GunCar)
with login_batch(agent_commander) as group2:
    agent_commander.login(camp="Red", position=(93, 70, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(94, 70, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(95, 70, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(96, 70, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(96, 69, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(95, 69, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(93, 69, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(94, 69, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(96, 68, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(95, 68, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(94, 68, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(93, 68, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(97, 70, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(97, 69, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(97, 68, 0), instance=BomberDrone)
with login_batch(agent_commander) as group3:
    agent_commander.login(camp="Red", position=(101, 96, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(101, 95, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(101, 94, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(102, 94, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(102, 95, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(102, 96, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(103, 96, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(103, 95, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(103, 94, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group4:
    agent_commander.login(camp="Red", position=(24, 39, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(25, 39, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(26, 39, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(27, 39, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(27, 38, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(25, 38, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(26, 38, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(24, 38, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(25, 37, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(26, 37, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(27, 37, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(24, 37, 0), instance=BomberDrone)
with login_batch(agent_commander) as group5:
    agent_commander.login(camp="Red", position=(16, 150, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(17, 150, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(18, 150, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(18, 149, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(17, 149, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(16, 149, 0), instance=BomberDrone)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(128, 16, 0), instance=Base)
agent_commander.login(camp="Blue", position=(31, 59, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(32, 59, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(33, 59, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(34, 59, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(34, 58, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(33, 58, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(31, 58, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(32, 58, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(31, 57, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(32, 57, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(33, 57, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(34, 57, 0), instance=GunCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(15, 122, 0), instance=Base)
agent_commander.login(camp="Green", position=(71, 87, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(72, 87, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(73, 87, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(73, 86, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(72, 86, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(71, 86, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(71, 85, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(72, 85, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(73, 85, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(73, 84, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(72, 84, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(71, 84, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(71, 83, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(72, 83, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(73, 83, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(73, 82, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(72, 82, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(71, 82, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(71, 81, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(72, 81, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(73, 81, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(99, 131, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(99, 130, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(99, 129, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(100, 129, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(100, 130, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(100, 131, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(101, 131, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(101, 130, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(101, 129, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(25, 68, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(26, 68, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(27, 68, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(27, 67, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(26, 67, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(25, 67, 0), instance=ArtilleryCar)


taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}前往摧毁绿方基地"),
                                (2,f"{group2}前往摧毁蓝方基地"),
                                (3,f"{group3}占领战场中央区域并待命"),
                                (4,f"{group4}前往摧毁绿方基地"),
                                (5,f"{group5}前往摧毁绿方基地"),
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
agent_commander.image.save("2_3.png")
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

print(group1,"进入(92,147处堡垒等待支援)")
print(group2,"利用兵种克制，攻击(72,84)处的绿方Guncar，掩护我方(102,95)处的防空车撤离")
print(group3,"被(72,84)处的绿方Guncar集群克制，应从(110,106)处的桥往上回撤，并打击(100,130)处的绿方无人机")
print(group4,"支援(33,58)处的蓝方军队，利用兵种克制打击(26,67)处的绿方火炮无人车")
print(group5,"继续进攻绿方基地")
print("绿方实力与我方相当，需要与蓝方合作，支援蓝方在(33,58)处的军队，提示他们进入(45,53)处的堡垒等待我方支援")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())