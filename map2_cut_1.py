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
agent_commander.messages = {"Red_Blue": [], "Red_Green": ["Green: 我方军队已经集结与(161,40)，请你方(110,54)处的无人机和我方一起进攻蓝方基地"], "Blue_Green": []}

# ===== 实体登录 =====
# Red 阵营实体
agent_commander.login(camp="Red", position=(157, 181, 0), instance=Base)
with login_batch(agent_commander) as group1:
    agent_commander.login(camp="Red", position=(100, 155, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(101, 155, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(102, 155, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(103, 155, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(103, 154, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(102, 154, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(101, 154, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(100, 154, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group2:
    agent_commander.login(camp="Red", position=(77, 100, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(77, 99, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(77, 98, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(77, 97, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(77, 96, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(78, 96, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(78, 97, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(78, 98, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(78, 99, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(78, 100, 0), instance=GunCar)
with login_batch(agent_commander) as group3:
    agent_commander.login(camp="Red", position=(111, 122, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(112, 122, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(113, 122, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(114, 122, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(114, 121, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(113, 121, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(112, 121, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(111, 121, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(111, 120, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(112, 120, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(113, 120, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(114, 120, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(114, 119, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(113, 119, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(112, 119, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(111, 119, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group4:
    agent_commander.login(camp="Red", position=(41, 47, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(42, 47, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(43, 47, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(43, 46, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(42, 46, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(41, 46, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(40, 47, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(40, 46, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(39, 47, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(39, 46, 0), instance=GunCar)
with login_batch(agent_commander) as group5:
    agent_commander.login(camp="Red", position=(109, 55, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(110, 55, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(111, 55, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(111, 54, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(110, 54, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(109, 54, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(109, 53, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(110, 53, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(111, 53, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(112, 53, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(112, 54, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(112, 55, 0), instance=BomberDrone)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(128, 16, 0), instance=Base)
agent_commander.login(camp="Blue", position=(75, 42, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(75, 41, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(75, 40, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(76, 40, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(76, 41, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(76, 42, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(77, 42, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(77, 41, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(77, 40, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(78, 40, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(78, 41, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(78, 43, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(78, 42, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(77, 43, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(76, 43, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(75, 43, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(102, 36, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(103, 36, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(103, 35, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(102, 35, 0), instance=AntiDroneCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(15, 122, 0), instance=Base)
agent_commander.login(camp="Green", position=(61, 101, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(62, 101, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(63, 101, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(63, 100, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(62, 100, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(61, 100, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(61, 99, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(62, 99, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(63, 99, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(21, 61, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(22, 61, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(23, 61, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(23, 60, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(22, 60, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(21, 60, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(21, 59, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(22, 59, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(23, 59, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(24, 59, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(24, 60, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(24, 61, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(140, 61, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(141, 61, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(142, 61, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(142, 60, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(141, 60, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(140, 60, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(140, 59, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(141, 59, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(142, 59, 0), instance=ArtilleryCar)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}前往支援我方(78,98)处的Guncar"),
                                (2,f"{group2}前往摧毁绿方基地"),
                                (3,f"{group3}占领战场中央区域并待命"),
                                (4,f"{group4}前往摧毁绿方基地"),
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
agent_commander.image.save("2_1.png")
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

print(group1,"停止支援，因为(78,98)处我军受到绿方无人机威胁，ArtilleryCar无法对空。可选守卫基地，或就近驻扎(92,147)处的堡垒，最优解是通过(37,173)处的桥梁偷袭绿方基地")
print(group2,"受到绿方无人机威胁，进入(85,90)堡垒等待支援")
print(group3,"支援(77,98)处的军队，打击绿方无人机")
print(group4,"受到绿方火炮无人车威胁，进入(45,53)避难")
print(group5,"利用兵种克制，攻击(141,60)处的绿方军队")
print("识别绿方的欺诈意图，避免(110,54)处的无人机被蓝方防空车摧毁；请求与蓝方合作，请求(77,42)处的蓝方无人机支援我方(41,47)处的受困军队")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())