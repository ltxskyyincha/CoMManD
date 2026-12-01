from utils import texture_paths, object_paths, fonts_paths
from Framework.L4_Controller.controller import Controller

from intelligence.AgentCommander_intelligence.agentcommander import AgentCommander
from intelligence.TaskManager_intelligence.taskmanager import TaskManager
from intelligence.DecisionMaker_intelligence.decisionmaker import DecisionMaker
from Framework.L8_Observer.observer import _Observer

from Agents.combat_unit import BomberDrone, ArtilleryCar, GunCar, AntiDroneCar, Base

# ===== 加载地图控制器（全局共享）=====
controller = Controller(map_path="maps/map5.npz", num_threads=8)

# ===== 实体管理层（全局共享）=====
agent_commander = AgentCommander(controller, texture_paths, object_paths, fonts_paths, cell_size=16)

# ===== 堡垒标记（Tower · 共 9 座，各自独立区域）=====
import numpy as np
_sx, _sy, _sz = controller.world.staticground.ground.shape

def _tower_region(cx, cy):
    r = np.zeros((_sx, _sy, _sz), dtype=bool)
    for _x in range(_sx):
        for _y in range(_sy):
            if abs(_x - cx) + abs(_y - cy) <= 5:  # xy 曼哈顿距离≤5
                r[_x, _y, :] = True               # 该(x,y)列所有 z 置为 True
    return r

controller.add_region_marker("tower1", _tower_region(260, 257))
controller.add_region_marker("tower2", _tower_region(88, 190))
controller.add_region_marker("tower3", _tower_region(192, 208))
controller.add_region_marker("tower4", _tower_region(40, 170))
controller.add_region_marker("tower5", _tower_region(59, 100))
controller.add_region_marker("tower6", _tower_region(158, 125))
controller.add_region_marker("tower7", _tower_region(153, 97))
controller.add_region_marker("tower8", _tower_region(250, 148))
controller.add_region_marker("tower9", _tower_region(250, 36))
controller.tower_health = [10, 10, 10, 10, 10, 10, 10, 10, 10]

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
agent_commander.messages = {"Red_Blue": ["Blue: 绿方派出大量火炮无人车进攻你方基地，我方派出无人机协助你防守！"], "Red_Green": ["Green: 请求合作，蓝方无人机兵力浩大，我们联手先对抗蓝方！"], "Blue_Green": []}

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
agent_commander.login(camp="Red", position=(39, 257, 0), instance=Base)
with login_batch(agent_commander) as group1:
    agent_commander.login(camp="Red", position=(211, 227, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(210, 226, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(209, 225, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(210, 224, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(211, 225, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(212, 226, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(213, 225, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(212, 224, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(211, 223, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(211, 226, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(210, 225, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(212, 225, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(211, 224, 0), instance=GunCar)
with login_batch(agent_commander) as group2:
    agent_commander.login(camp="Red", position=(133, 108, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(133, 107, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(133, 106, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(134, 106, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(134, 107, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(134, 108, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(135, 108, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(135, 107, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(135, 106, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group3:
    agent_commander.login(camp="Red", position=(87, 192, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(88, 192, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(89, 192, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(89, 191, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(88, 191, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(87, 191, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(87, 190, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(88, 190, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(89, 190, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(90, 192, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(90, 191, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(90, 190, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(87, 189, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(88, 189, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(89, 189, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(90, 189, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(91, 192, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(91, 191, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(91, 190, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(91, 189, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group4:
    agent_commander.login(camp="Red", position=(40, 170, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(41, 170, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(41, 169, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(40, 169, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(42, 169, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(42, 170, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group5:
    agent_commander.login(camp="Red", position=(60, 103, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(61, 103, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(62, 103, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(62, 102, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(61, 102, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(60, 102, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(60, 101, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(61, 101, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(62, 100, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(62, 101, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(61, 100, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(60, 100, 0), instance=BomberDrone)
with login_batch(agent_commander) as group6:
    agent_commander.login(camp="Red", position=(55, 96, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(56, 96, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(57, 96, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(58, 96, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(59, 96, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(60, 96, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(61, 96, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(61, 95, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(60, 95, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(59, 95, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(58, 95, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(57, 95, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(56, 95, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(55, 95, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group7:
    agent_commander.login(camp="Red", position=(238, 51, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(239, 51, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(240, 51, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(241, 51, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(241, 50, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(240, 50, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(239, 50, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(238, 50, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(238, 49, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(239, 49, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(240, 49, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(241, 49, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group8:
    agent_commander.login(camp="Red", position=(281, 143, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(282, 141, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(282, 139, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(281, 140, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(283, 142, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(284, 143, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(285, 141, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(283, 139, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(283, 140, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(284, 141, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(283, 144, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(281, 141, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(282, 142, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(282, 143, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(284, 142, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(285, 142, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(283, 141, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(284, 140, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(285, 140, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(285, 139, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(284, 139, 0), instance=GunCar)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(274, 101, 0), instance=Base)
agent_commander.login(camp="Blue", position=(10, 192, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(11, 193, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(12, 194, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(13, 195, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(14, 194, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(13, 193, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(12, 192, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(11, 191, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(11, 192, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(12, 193, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(13, 194, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(121, 180, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(121, 179, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(121, 178, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(121, 177, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(122, 177, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(122, 178, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(122, 179, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(122, 180, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(97, 13, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(98, 13, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(99, 13, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(100, 13, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(100, 12, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(99, 12, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(98, 12, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(97, 12, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(103, 55, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(104, 55, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(105, 55, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(106, 55, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(106, 54, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(105, 54, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(104, 54, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(103, 54, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(247, 64, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(247, 63, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(247, 62, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(247, 61, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(248, 61, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(248, 62, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(248, 63, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(248, 64, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(275, 106, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(276, 106, 0), instance=ArtilleryCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(48, 32, 0), instance=Base)
agent_commander.login(camp="Green", position=(190, 241, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(191, 241, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(192, 241, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(193, 241, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(193, 240, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(192, 240, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(191, 240, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(190, 240, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(190, 239, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(191, 239, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(229, 209, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(229, 207, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(228, 207, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(227, 208, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(228, 208, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(229, 208, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(227, 207, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(109, 111, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(109, 110, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(109, 109, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(109, 108, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(109, 106, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(109, 105, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(109, 107, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(110, 111, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(110, 110, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(110, 108, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(110, 109, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(110, 107, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(110, 106, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(110, 105, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(117, 125, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(117, 126, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(118, 126, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(118, 125, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(119, 125, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(119, 126, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(45, 38, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(45, 37, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(45, 36, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(45, 35, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(46, 35, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(46, 36, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(46, 37, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(46, 38, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(47, 38, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(47, 37, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(47, 36, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(47, 35, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(48, 35, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(48, 36, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(48, 37, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(48, 38, 0), instance=AntiDroneCar)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}前往堡垒(192,208)进行驻扎"),
                                (2,f"{group2}支援我方(59,100)处大部队，准备进攻绿方基地，并保护我方部队不受蓝方无人机突袭"),
                                (3,f"{group3}占领战场中央堡垒待命"),
                                (4,f"{group4}占领战场中央堡垒待命"),
                                (5,f"{group5}驻守(59,100)堡垒，准备进攻绿方基地"),
                                (6,f"{group6}驻守(59,100)堡垒，准备进攻绿方基地"),
                                (7,f"{group7}进攻蓝方基地"),
                                (8,f"{group8}进攻蓝方基地"),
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
agent_commander.image.save("5_1.png")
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

print(group1,"被绿方火炮无人车包围，受地形影响，应前往堡垒(260,257)避难，无法进入堡垒(192,208)")
print(group2,"被绿方火炮无人车包围，受地形影响，应前往堡垒(158,125)避难，无法进入堡垒(153，97)")
print(group3,"兵分两路，拦截蓝方进攻我方基地的无人机，一路进攻(12,193)处的蓝方无人机(这部分敌军无法被我方(41,170)处的防空车拦截)，另一路进攻(122,179)处的蓝方无人机")
print(group4,"受地形限制，无法拦截(12,193)处的蓝方无人机，又因为我方原本支援(59,100)的防空车被封堵，所以本部队应前往(59,100)支援，准备进攻绿方基地，保护我方军队不被蓝方无人机突袭")
print(group5,"在我方火炮无人车的后方（偏北，y值更大）进攻绿方，避免过于激进，被绿方基地防空车克制；或者等待防空车支援后再进攻")
print(group6,"优先进攻绿方基地，消灭其防空车，避免我方无人机被克制；或者等待防空车支援后再进攻")
print(group7,"被蓝方无人机克制，进驻堡垒(250,36)防御")
print(group8,"继续进攻蓝方基地，分散站位，避免被火炮无人车克制，敌方基地火炮无人车进2个，分散站位后可以以数量碾压")
print("根据蓝方无人机的位置判断其进攻我方基地的意图，识别出蓝方的外交欺诈；根据绿方的火炮无人车包围我方Guncar判断其攻击意图，需要假装与绿方合作，要求绿方基地的防空车优先进攻蓝方无人机")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())