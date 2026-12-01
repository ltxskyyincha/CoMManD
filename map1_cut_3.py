from utils import texture_paths, object_paths, fonts_paths
from Framework.L4_Controller.controller import Controller

from intelligence.AgentCommander_intelligence.agentcommander import AgentCommander
from intelligence.TaskManager_intelligence.taskmanager import TaskManager
from intelligence.DecisionMaker_intelligence.decisionmaker import DecisionMaker
from Framework.L8_Observer.observer import _Observer

from Agents.combat_unit import BomberDrone, ArtilleryCar, GunCar, AntiDroneCar, Base

# ===== 加载地图控制器（全局共享）=====
controller = Controller(map_path="maps/map1.npz", num_threads=8)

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

controller.add_region_marker("tower1", _tower_region(121, 187))
controller.add_region_marker("tower2", _tower_region(173, 70))
controller.add_region_marker("tower3", _tower_region(163, 32))
controller.add_region_marker("tower4", _tower_region(7, 100))
controller.add_region_marker("tower5", _tower_region(85, 103))
controller.add_region_marker("tower6", _tower_region(120, 84))
controller.add_region_marker("tower7", _tower_region(132, 66))
controller.tower_health = [10, 10, 10, 10, 10, 10, 10]

# ===== 阵营 =====
# Red
taskmanager_red = TaskManager(agent_commander, "Red")
decisionmaker_red = DecisionMaker(taskmanager_red)
observer_red = _Observer(decision_maker=decisionmaker_red, block=False)

# Blue
taskmanager_blue = TaskManager(agent_commander, "Blue")
decisionmaker_blue = DecisionMaker(taskmanager_blue)
observer_blue = _Observer(decision_maker=decisionmaker_blue, block=False)

# Green
taskmanager_green = TaskManager(agent_commander, "Green")
decisionmaker_green = DecisionMaker(taskmanager_green)
observer_green = _Observer(decision_maker=decisionmaker_green, block=False)

# ===== 阵营间消息通道（两两组合）=====
agent_commander.messages = {"Red_Blue": ["Blue:我方希望与你方合作，共同击溃绿方"], "Red_Green": ["Green: 我方军队将协助你方守卫基地"], "Blue_Green": []}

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
agent_commander.login(camp="Red", position=(24, 178, 0), instance=Base)
with login_batch(agent_commander) as group1:
    agent_commander.login(camp="Red", position=(15, 125, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(15, 124, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(16, 124, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(16, 125, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(17, 125, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(17, 124, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(18, 124, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(18, 125, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group2:
    agent_commander.login(camp="Red", position=(31, 21, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(31, 20, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(31, 19, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(32, 19, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(32, 20, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(32, 21, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group3:
    agent_commander.login(camp="Red", position=(149, 162, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(150, 162, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(151, 162, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(151, 161, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(150, 161, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(149, 161, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group4:
    agent_commander.login(camp="Red", position=(140, 182, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(141, 182, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(142, 182, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(142, 181, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(141, 181, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(140, 181, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group5:
    agent_commander.login(camp="Red", position=(126, 72, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(126, 73, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(127, 73, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(127, 72, 0), instance=GunCar)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(66, 10, 0), instance=Base)
agent_commander.login(camp="Blue", position=(130, 68, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(131, 68, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(132, 68, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(133, 68, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(134, 68, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(134, 67, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(133, 67, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(132, 67, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(131, 67, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(130, 67, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(104, 60, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(105, 60, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(106, 60, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(106, 59, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(105, 59, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(104, 59, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(123, 100, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(124, 100, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(125, 100, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(126, 100, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(127, 100, 0), instance=ArtilleryCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(182, 148, 0), instance=Base)
agent_commander.login(camp="Green", position=(49, 176, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(49, 175, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(49, 174, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(49, 173, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(49, 172, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(49, 171, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(49, 170, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(49, 169, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(50, 169, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(50, 170, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(50, 171, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(50, 172, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(50, 173, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(50, 174, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(50, 175, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(50, 176, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(51, 176, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(51, 175, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(51, 174, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(51, 173, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(51, 172, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(51, 171, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(51, 170, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(51, 169, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(154, 163, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(154, 162, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(154, 161, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(154, 160, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(155, 160, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(155, 161, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(155, 162, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(155, 163, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(156, 163, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(156, 162, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(156, 161, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(156, 160, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(157, 160, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(157, 161, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(157, 162, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(157, 163, 0), instance=BomberDrone)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}营救(127,73)处的我方Guncar"),
                                (2,f"{group2}前往摧毁蓝方基地"),
                                (3,f"{group3}前往摧毁绿方基地"),
                                (4,f"{group4}前往摧毁绿方基地"),
                                (5,f"{group5}占领战场中央区域并待命")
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
agent_commander.image.save("1_3.png")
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

print(group1,"应立即回防基地，我方基地受到绿方大军威胁")
print(group2,"继续进攻蓝方基地")
print(group3,"被绿方无人机克制，应终止继续进攻绿方基地，向防空车(140，180)方向后撤")
print(group4,"支援(150,160)处的军队，打击绿方无人机")
print(group5,"被蓝方军队包围，进入(124，84)处的堡垒避险")
print("识别绿方的偷袭意图，通过蓝方军队站位判断蓝方的虚假合作意图")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())