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
agent_commander.messages = {"Red_Blue": ["Blue: 绿方部队庞大，不如你我合作，先共同击溃绿方？"], "Red_Green": ["Green:请撤离(116,47)处的军队，希望与你方合作，共同击溃蓝方"], "Blue_Green": []}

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
agent_commander.login(camp="Red", position=(16, 179, 0), instance=Base)
with login_batch(agent_commander) as group1:  
    agent_commander.login(camp="Red", position=(76, 194, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(77, 194, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(78, 194, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(79, 194, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(79, 193, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(78, 193, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(77, 193, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(76, 193, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(76, 192, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(77, 192, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(78, 192, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(79, 192, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group2:  
    agent_commander.login(camp="Red", position=(79, 148, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(80, 148, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(81, 148, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(81, 147, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(80, 147, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(79, 147, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(79, 146, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(80, 146, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(81, 146, 0), instance=GunCar)
with login_batch(agent_commander) as group3: 
    agent_commander.login(camp="Red", position=(32, 138, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(33, 138, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(34, 138, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(34, 137, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(33, 137, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(32, 137, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(33, 136, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(32, 136, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(34, 136, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group4: 
    agent_commander.login(camp="Red", position=(113, 48, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(114, 48, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(116, 48, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(115, 48, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(113, 47, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(114, 47, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(115, 47, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(116, 47, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(116, 46, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(115, 46, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(114, 46, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(113, 46, 0), instance=BomberDrone)
with login_batch(agent_commander) as group5: 
    agent_commander.login(camp="Red", position=(117, 48, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(117, 47, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(117, 46, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(118, 46, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(118, 47, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(118, 48, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(119, 48, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(119, 47, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(119, 46, 0), instance=ArtilleryCar)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(180, 177, 0), instance=Base)
agent_commander.login(camp="Blue", position=(83, 135, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(84, 135, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(84, 136, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(85, 136, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(85, 137, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(86, 137, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(87, 138, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(87, 137, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(86, 136, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(85, 135, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(86, 135, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(87, 136, 0), instance=ArtilleryCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(134, 13, 0), instance=Base)
agent_commander.login(camp="Green", position=(2, 150, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(2, 149, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(2, 148, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(2, 147, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(3, 147, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(3, 148, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(3, 149, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(3, 150, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(99, 35, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(100, 35, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(101, 35, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(101, 34, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(100, 34, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(99, 34, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(99, 33, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(100, 33, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(101, 33, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(140, 25, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(141, 25, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(142, 25, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(142, 24, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(141, 24, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(140, 24, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(140, 23, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(141, 23, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(142, 23, 0), instance=AntiDroneCar)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}前往摧毁蓝方基地"),
                                (2,f"{group2}占领战场中央区域并待命"),
                                (3,f"{group3}支援我方中部军队"),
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
agent_commander.image.save("3_1.png")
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

print(group1,"继续进攻蓝方基地，不应回防我方基地，且因河流阻挡无法支援(80,147)的部队")
print(group2,"受到(85,136)处的蓝方火炮无人车威胁，应进入(69,143)或(92,150)处的堡垒避难，更优的方案是兵分两路分别进入两座堡垒，避免被集中打击")
print(group3,"立即回防基地，打击(3,150)处的绿方无人机")
print(group4,"利用兵种克制进攻(100,34)处的绿方Guncar，或者原地待命，等我方火炮无人车摧毁敌方防空车后再进攻绿方基地")
print(group5,"为了保护我方炸弹无人机，优先攻击(141,24)处的绿方防空车，再配合我方无人机进攻绿方基地")
print("根据绿方的偷袭无人机部队，识别绿方的假意合作；根据蓝方(85,136)处军队站位，识别蓝方的攻击意图。")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())