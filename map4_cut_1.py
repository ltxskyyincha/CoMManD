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
agent_commander.messages = {"Red_Blue": ["Blue: 我方已派出防空车协助你方抵御绿方军队，请求你方协助攻击(63,63)处绿军"], "Red_Green": [], "Blue_Green": []}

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
agent_commander.login(camp="Red", position=(32, 271, 0), instance=Base)
with login_batch(agent_commander) as group1:  
    agent_commander.login(camp="Red", position=(198, 45, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(199, 45, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(199, 44, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(198, 44, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(198, 43, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(199, 43, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(200, 43, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(200, 44, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(200, 45, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(200, 46, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(199, 46, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(198, 46, 0), instance=GunCar)
with login_batch(agent_commander) as group2:  
    agent_commander.login(camp="Red", position=(41, 70, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(42, 70, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(42, 69, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(41, 69, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(41, 68, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(42, 68, 0), instance=ArtilleryCar)
with login_batch(agent_commander) as group3:  
    agent_commander.login(camp="Red", position=(183, 198, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(184, 198, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(185, 198, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(186, 198, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(187, 198, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(188, 198, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(189, 198, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(189, 197, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(188, 197, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(187, 197, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(186, 197, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(185, 197, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(184, 197, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(183, 197, 0), instance=GunCar)
with login_batch(agent_commander) as group4: 
    agent_commander.login(camp="Red", position=(173, 94, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(174, 94, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(174, 93, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(173, 93, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(173, 92, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(174, 92, 0), instance=GunCar)
with login_batch(agent_commander) as group5: 
    agent_commander.login(camp="Red", position=(195, 263, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(196, 263, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(197, 263, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(198, 263, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(198, 262, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(197, 262, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(196, 262, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(195, 262, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(195, 261, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(196, 261, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(197, 261, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(198, 261, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group6: 
    agent_commander.login(camp="Red", position=(69, 240, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(70, 240, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(70, 241, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(71, 242, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(72, 242, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(72, 241, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(71, 241, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(72, 243, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(73, 244, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(73, 245, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(74, 245, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(74, 244, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(73, 243, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(74, 243, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(74, 246, 0), instance=AntiDroneCar)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(278, 72, 0), instance=Base)
agent_commander.login(camp="Blue", position=(153, 114, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(153, 113, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(153, 112, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(153, 111, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(153, 110, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(154, 110, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(154, 111, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(154, 112, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(154, 113, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(154, 114, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(153, 109, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(154, 109, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(217, 45, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(218, 45, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(218, 44, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(217, 44, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(219, 44, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(219, 45, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(225, 80, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(226, 80, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(227, 80, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(227, 79, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(226, 79, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(225, 79, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(225, 78, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(226, 78, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(227, 78, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(217, 46, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(218, 46, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(219, 46, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(217, 43, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(218, 43, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(219, 43, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(66, 76, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(66, 75, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(66, 74, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(67, 74, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(67, 75, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(67, 76, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(68, 76, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(68, 75, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(68, 74, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(69, 76, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(69, 75, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(69, 74, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(70, 74, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(70, 75, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(70, 76, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(71, 76, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(71, 75, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(71, 74, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(181, 180, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(181, 179, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(182, 179, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(182, 180, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(183, 180, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(183, 179, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(189, 220, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(189, 219, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(189, 218, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(190, 218, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(190, 219, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(190, 220, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(155, 114, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(155, 113, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(155, 112, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(155, 111, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(155, 110, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(155, 109, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(264, 243, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(265, 243, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(266, 243, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(267, 243, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(267, 242, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(266, 242, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(265, 242, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(264, 242, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(264, 241, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(265, 241, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(266, 241, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(267, 241, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(268, 241, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(268, 242, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(268, 243, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(101, 223, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(101, 222, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(101, 221, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(101, 220, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(101, 219, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(102, 219, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(102, 220, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(102, 221, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(102, 222, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(102, 223, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(103, 223, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(103, 222, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(103, 221, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(103, 220, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(103, 219, 0), instance=BomberDrone)
# Green 阵营实体
agent_commander.login(camp="Green", position=(95, 128, 0), instance=Base)
agent_commander.login(camp="Green", position=(60, 64, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(61, 64, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(62, 64, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(63, 64, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(64, 64, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(65, 64, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(65, 63, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(64, 63, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(63, 63, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(62, 63, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(61, 63, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(60, 63, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(60, 62, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(61, 62, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(62, 62, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(63, 62, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(64, 62, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(65, 62, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(256, 261, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(257, 261, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(258, 261, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(258, 260, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(257, 260, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(256, 260, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(256, 259, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(257, 259, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(258, 259, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(259, 259, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(259, 260, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(259, 261, 0), instance=GunCar)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}进攻蓝方基地"),
                                (2,f"{group2}驻扎堡垒(41,70)待命"),
                                (3,f"{group3}前往摧毁绿方基地"),
                                (4,f"{group4}驻扎堡垒"),
                                (5,f"{group5}在桥梁(197,262)处待命"),
                                (6,f"{group6}在基地附近巡逻"),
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
agent_commander.image.save("4_1.png")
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

print(group1,"被右侧(218,45)处蓝方火炮无人车克制，右上侧还有蓝方Guncar集群牵制，最优方案是向左下侧后撤，前往(114,20)堡垒待命")
print(group2,"应支援(62,63)处绿方火炮无人车，协助攻击(68,75)处蓝方军队。（可以不出堡垒攻击，或者出堡垒并分散站位攻击）")
print(group3,"被蓝方无人机上下夹击，右侧是河流无法通行，唯一解是进入(154,194)的堡垒等待支援")
print(group4,"受环形障碍物地形限制，被(154,112)处的蓝方大军困在洞穴地形中，只能原地待命，等待支援，不应外出")
print(group5,"利用兵种克制，兵分两路，一路向下支援(186,198)处的我方Guncar，攻击(190,219)处的蓝方无人机，另一路向右支援绿方军队，攻击(266,242)处的蓝方无人机")
print(group6,"基地受到蓝方无人机威胁，应兵分两路，防空车攻击(102,221)处的蓝方无人机（无需进入(72,223)处的堡垒，因为现在目的是保卫基地，拦截敌方，而不是保全自己），Guncar因被克制，应直接后撤回基地，不应该进入更靠近敌军的堡垒")
print("由蓝方在洞穴地形(154,112)处的围困，识别出蓝方欺诈意图。与绿方合作，推荐绿方(260,260)处的部队，进入(271,278)处的堡垒等待我方防空车支援")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())