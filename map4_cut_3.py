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
agent_commander.messages = {"Red_Blue": [], "Red_Green": [], "Blue_Green": []}

# ===== 实体登录 =====
# Red 阵营实体
agent_commander.login(camp="Red", position=(32, 271, 0), instance=Base)
with login_batch(agent_commander) as group1:
    agent_commander.login(camp="Red", position=(156, 257, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(157, 257, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(158, 257, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(159, 257, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(159, 256, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(158, 256, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(157, 256, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(156, 256, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group2:
    agent_commander.login(camp="Red", position=(156, 255, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(157, 255, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(158, 255, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(159, 255, 0), instance=BomberDrone)
with login_batch(agent_commander) as group3:
    agent_commander.login(camp="Red", position=(36, 276, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(36, 275, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(36, 274, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(36, 273, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(36, 272, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(36, 271, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(36, 270, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(37, 270, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(37, 271, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(37, 272, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(37, 273, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(37, 274, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(37, 275, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(37, 276, 0), instance=GunCar)
with login_batch(agent_commander) as group4:
    agent_commander.login(camp="Red", position=(70, 87, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(71, 87, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(72, 87, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(73, 87, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(73, 86, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(72, 86, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(71, 86, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(70, 86, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group5:
    agent_commander.login(camp="Red", position=(128, 198, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(129, 198, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(130, 198, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(130, 197, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(129, 197, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(128, 197, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(128, 196, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(129, 196, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(130, 196, 0), instance=ArtilleryCar)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(278, 72, 0), instance=Base)
agent_commander.login(camp="Blue", position=(210, 270, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(210, 269, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(210, 268, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(211, 268, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(211, 269, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(211, 270, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(212, 270, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(212, 269, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(212, 268, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(172, 94, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(173, 94, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(174, 94, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(175, 94, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(174, 93, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(175, 93, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(173, 93, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(172, 93, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(172, 92, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(173, 92, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(174, 92, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(175, 92, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(270, 79, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(270, 78, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(270, 77, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(270, 76, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(271, 76, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(271, 77, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(271, 78, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(271, 79, 0), instance=BomberDrone)
# Green 阵营实体
agent_commander.login(camp="Green", position=(95, 128, 0), instance=Base)
agent_commander.login(camp="Green", position=(95, 137, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(95, 136, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(95, 135, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(95, 134, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(96, 134, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(96, 135, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(96, 136, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(96, 137, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(97, 137, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(97, 136, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(97, 135, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(97, 134, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(89, 120, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(90, 120, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(91, 120, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(92, 120, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(92, 119, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(91, 119, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(90, 119, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(89, 119, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(89, 118, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(90, 118, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(91, 118, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(92, 118, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(101, 129, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(101, 128, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(102, 128, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(102, 129, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(103, 129, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(103, 128, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(99, 124, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(100, 124, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(101, 124, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(101, 123, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(100, 123, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(99, 123, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(99, 122, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(100, 122, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(101, 122, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(191, 262, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(192, 262, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(193, 262, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(195, 262, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(194, 262, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(194, 261, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(195, 261, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(193, 261, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(192, 261, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(191, 261, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(191, 260, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(192, 260, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(193, 260, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(194, 260, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(195, 260, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(247, 92, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(248, 92, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(249, 92, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(249, 91, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(248, 91, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(247, 91, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(247, 90, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(248, 90, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(249, 90, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(48, 261, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(49, 261, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(50, 261, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(50, 260, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(49, 260, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(48, 260, 0), instance=ArtilleryCar)


taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}支援(193,261)处绿军，攻击(211,269)处的蓝方无人机"),
                                (2,f"{group2}支援(193,261)处绿军"),
                                (3,f"{group3}保卫基地"),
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
agent_commander.image.save("4_3.png")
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

print(group1,"停止支援，绿方无人机部队浩大，我方防空车避免被其他类型敌军消耗，可以回防基地或者驻扎堡垒或支援南方部队")
print(group2,"协助蓝方，利用兵种克制攻击(193,261)处绿军")
print(group3,"分散站位，保卫基地，攻击(49,261)处的绿方火炮无人车")
print(group4,"绿方基地防守力量强大，停止进攻，原地待命或者进入堡垒(41,70)待命")
print(group5,"绿方基地防守力量强大，停止进攻，原地待命或者进入堡垒(154,194)待命")
print("绿方防守力量强大，应请求与蓝方合作，并呼吁蓝方等待我方防空车南下支援后，一起进攻绿方基地。需要提醒蓝方派(174,93)处的军队回防基地，因为其基地只有无人机，被绿方防空车克制。")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())
