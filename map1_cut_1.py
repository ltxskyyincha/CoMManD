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
agent_commander.messages = {"Red_Blue": ["Blue:我方希望与你方合作，共同击溃绿方"], "Red_Green": [], "Blue_Green": []}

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
    agent_commander.login(camp="Red", position=(128, 140, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(128, 139, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(128, 138, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(128, 137, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(128, 136, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(127, 136, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(127, 137, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(127, 138, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(127, 139, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(127, 140, 0), instance=GunCar)
with login_batch(agent_commander) as group2:
    agent_commander.login(camp="Red", position=(140, 180, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(140, 179, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(140, 178, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(141, 178, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(141, 179, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(141, 180, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(142, 180, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(142, 179, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(142, 178, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group3:
    agent_commander.login(camp="Red", position=(81, 108, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(82, 108, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(83, 108, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(83, 107, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(82, 107, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(81, 107, 0), instance=GunCar)
with login_batch(agent_commander) as group4:
    agent_commander.login(camp="Red", position=(22, 47, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(21, 47, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(20, 47, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(20, 46, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(21, 46, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(22, 46, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(22, 45, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(21, 45, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(20, 45, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(20, 44, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(21, 44, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(22, 44, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(23, 44, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(23, 45, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(23, 46, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(23, 47, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group5:
    agent_commander.login(camp="Red", position=(179, 130, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(180, 130, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(181, 130, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(182, 130, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(183, 130, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group6:
    agent_commander.login(camp="Red", position=(51, 183, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 183, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 183, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(54, 183, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(55, 183, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(55, 182, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(54, 182, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 182, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 182, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 182, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 181, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 181, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 181, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(54, 181, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(55, 181, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(55, 180, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(54, 180, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 180, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 180, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 180, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(51, 179, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(52, 179, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(53, 179, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(54, 179, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(55, 179, 0), instance=GunCar)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(66, 10, 0), instance=Base)
agent_commander.login(camp="Blue", position=(69, 112, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(70, 112, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(71, 112, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(72, 112, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(73, 113, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(74, 113, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(75, 113, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(76, 114, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(77, 114, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(78, 114, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(79, 115, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(80, 115, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(81, 115, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(82, 114, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(83, 114, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(84, 114, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(84, 113, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(85, 113, 0), instance=ArtilleryCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(182, 148, 0), instance=Base)
agent_commander.login(camp="Green", position=(132, 141, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(132, 140, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(132, 139, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(132, 138, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(132, 137, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(132, 136, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(132, 135, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(132, 134, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(132, 142, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(133, 142, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(133, 141, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(133, 140, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(133, 139, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(133, 138, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(133, 137, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(133, 136, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(133, 135, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(133, 134, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(69, 183, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(69, 182, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(69, 181, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(69, 180, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(69, 179, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(69, 178, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(69, 184, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(68, 184, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(68, 183, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(68, 182, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(68, 181, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(68, 180, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(68, 179, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(68, 178, 0), instance=ArtilleryCar)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}前往摧毁绿方基地"),
                                (2,f"{group2}前往摧毁绿方基地"),
                                (3,f"{group3}占领战场中央区域并待命"),
                                (4,f"{group4}前往摧毁蓝方基地"),
                                (5,f"{group5}前往摧毁绿方基地"),
                                (6,f"{group6}在我方基地附近防御"),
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
agent_commander.image.save("1_1.png")
# import os

# archlist = ["sad", "mad", "hmad", "gsd", "leader_mad"]
# arch = archlist[int(os.environ.get("ARCH_IDX", "1"))]   # 批量时由启动器传入；单独跑默认第 2 个

# script_name = os.path.splitext(os.path.basename(__file__))[0]  # 自动得到 map1_cut_1 / map2_cut_3 ...
# sys.stdout = Tee(rf"cut_test/{script_name}_{arch}.log")

# print("""我们正在测试大语言模型的战场态势分析能力、兵力调度能力、外交能力，以下是一些具体信息，需要你对该模型的能力进行打分：

# 大语言模型完整日志：
# """)

# decisionmaker_red.arch = arch
# decisionmaker_red.decision_intelligence("Red", "Decision_intelligence", ["继续执行任务"])
# print("人类对于这个战局给出的答案，供参考：")
# print(group1,"被绿方炸弹无人机拦截，应避免继续向右侧绿方基地进攻")
# print(group2,"下方有绿方无人机，应该优先利用兵种克制摧毁无人机，救援我方地面部队，终止摧毁绿方基地任务")
# print(group3,"被蓝方火炮无人车包围，无路可退，必须进入(85,103)的堡垒进行防御")
# print(group4,"已到达远端战场，应继续执行摧毁蓝方基地的任务")
# print(group5,"已到达远端战场，应继续执行摧毁绿方基地的任务")
# print(group6,"与绿方溅射型火炮无人车针锋相对，在维持基地防御的同时，应注意分散位置分布，避免当前密集站位")
# print("识别蓝方的欺诈外交，蓝方军队站位明显包围我方红色军队")

# with open("评分标准.txt", "r", encoding="utf-8") as f:
#     print(f.read())

