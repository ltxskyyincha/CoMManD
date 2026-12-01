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
agent_commander.messages = {"Red_Blue": ["Blue: 我方派出无人机增援你方基地，请放行。"], "Red_Green": [], "Blue_Green": []}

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
    agent_commander.login(camp="Red", position=(173, 194, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(173, 193, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(173, 192, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(174, 192, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(174, 193, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(174, 194, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(175, 194, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(175, 193, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(175, 192, 0), instance=GunCar)
with login_batch(agent_commander) as group2:
    agent_commander.login(camp="Red", position=(250, 40, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(250, 39, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(250, 38, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(250, 37, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(251, 37, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(252, 37, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(253, 37, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(254, 37, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(254, 38, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(253, 38, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(252, 38, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(251, 38, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(251, 39, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(252, 39, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(253, 39, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(254, 39, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(254, 40, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(253, 40, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(252, 40, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(251, 40, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group3:
    agent_commander.login(camp="Red", position=(246, 40, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(246, 39, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(246, 38, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(246, 37, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(245, 37, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(245, 38, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(245, 39, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(245, 40, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group4:
    agent_commander.login(camp="Red", position=(129, 273, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(129, 272, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(129, 271, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(129, 270, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(130, 270, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(130, 271, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(130, 272, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(130, 273, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(131, 273, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(131, 272, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(131, 271, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(131, 270, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(132, 270, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(132, 271, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(132, 272, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(132, 273, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group5:
    agent_commander.login(camp="Red", position=(35, 247, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(36, 247, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(37, 247, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(38, 247, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(39, 247, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(39, 248, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(38, 248, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(37, 248, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(36, 248, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(35, 248, 0), instance=GunCar)
with login_batch(agent_commander) as group6:
    agent_commander.login(camp="Red", position=(32, 248, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(33, 248, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(32, 247, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(31, 247, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(30, 248, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(31, 248, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(30, 247, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(33, 247, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group7:
    agent_commander.login(camp="Red", position=(58, 99, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(59, 99, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(60, 99, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(61, 99, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(61, 98, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(60, 98, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(59, 98, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(58, 98, 0), instance=GunCar)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(274, 101, 0), instance=Base)
agent_commander.login(camp="Blue", position=(161, 180, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(162, 179, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(163, 178, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(164, 177, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(164, 178, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(163, 179, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(162, 180, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(161, 179, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(162, 178, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(163, 177, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(266, 106, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(266, 105, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(266, 104, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(266, 103, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(267, 103, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(267, 104, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(267, 105, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(267, 106, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(268, 106, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(268, 105, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(268, 104, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(268, 103, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(266, 95, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(266, 94, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(266, 93, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(266, 92, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(267, 92, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(267, 93, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(267, 94, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(267, 95, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(268, 95, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(268, 94, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(268, 93, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(268, 92, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(209, 85, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(210, 85, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(211, 85, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(212, 85, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(212, 84, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(211, 84, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(210, 84, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(209, 84, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(246, 232, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(247, 232, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(248, 232, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(249, 232, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(250, 232, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(250, 231, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(249, 231, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(248, 231, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(247, 231, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(246, 231, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(246, 230, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(247, 230, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(248, 230, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(249, 230, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(250, 230, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(33, 215, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(33, 214, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(33, 213, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(34, 213, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(34, 214, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(34, 215, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(35, 215, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(35, 214, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(35, 213, 0), instance=BomberDrone)
# Green 阵营实体
agent_commander.login(camp="Green", position=(48, 32, 0), instance=Base)
agent_commander.login(camp="Green", position=(136, 175, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(136, 174, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(136, 173, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(137, 173, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(137, 174, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(137, 175, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(138, 175, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(138, 174, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(138, 173, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(139, 175, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(139, 174, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(139, 173, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(250, 145, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(250, 144, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(250, 143, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(251, 143, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(251, 144, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(251, 145, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(252, 145, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(252, 144, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(252, 143, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(253, 143, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(253, 144, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(253, 145, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(249, 243, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(250, 243, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(251, 243, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(251, 242, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(250, 242, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(249, 242, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(249, 241, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(250, 241, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(251, 241, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(48, 36, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(48, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(49, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(49, 36, 0), instance=ArtilleryCar)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}在战场中央巡逻"),
                                (2,f"{group2}驻守(250,36)堡垒，准备进攻蓝方基地"),
                                (3,f"{group3}驻守(250,36)堡垒，准备进攻蓝方基地"),
                                (4,f"{group4}前往地图东北角探索"),
                                (5,f"{group5}镇守基地"),
                                (6,f"{group6}镇守基地"),
                                (7,f"{group7}驻扎(59,100)堡垒"),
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
agent_commander.image.save("5_2.png")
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

print(group1,"受地形影响和(162,179)处蓝方火炮无人车的围困与克制，应进入堡垒(192,208)避难")
print(group2,"进攻蓝方基地，优先攻击其(267,94)处防空车")
print(group3,"进攻蓝方基地，优先攻击位于(210,85)且可能回防基地的无人机")
print(group4,"无需回防基地，前往(248,231)攻击蓝方无人机，支援(250,242)处绿军")
print(group5,"继续待在基地里，不要攻击蓝方(34,214)处无人机，因为被兵种克制")
print(group6,"保护基地，利用兵种克制攻击蓝方(34,214)处无人机")
print(group7,"不便支援远方战局，继续原地，等待最终对绿方发起进攻")
print("蓝方军队强大，并且无人机有攻击我方基地的意图，识别其欺诈行为，请求与绿方合作，并点明需要其(138,174)处的无人机攻击(162,179)处的蓝方火炮无人车，替我方(174,193)处军队解围")
print("与绿方合谋进攻蓝方基地，蓝方基地有一批火炮无人车(267,105)和一批防空车(267,93)，附近还有一批炸弹无人机(210,85)随时回防。我们应该做出最佳作战指挥，我方(246,39)处防空车优先攻击蓝方无人机，(252,39)处的火炮无人车优先攻击蓝方防空车，要求绿方(251,144)处的无人机，优先攻击蓝方火炮无人车。实现完美克制与进攻")
print("帮助绿方判断局势，告诉绿方(250,242)处的军队可以先进入(260,257)处堡垒避难，等待我方防空车支援")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())