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
agent_commander.messages = {"Red_Blue": ["Blue: 绿方地面部队强大，请求与我方(210,81)处的防空车一起进攻绿方基地"], "Red_Green": ["Green: 我方(175,194)处防空车被蓝方军队追击，请求支援"], "Blue_Green": []}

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
    agent_commander.login(camp="Red", position=(35, 254, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(35, 253, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(36, 254, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(36, 253, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(37, 254, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(37, 253, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(38, 254, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(38, 253, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(39, 254, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(39, 253, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(40, 254, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(40, 253, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(41, 254, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(41, 253, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(35, 252, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(36, 252, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(37, 252, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(38, 252, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(39, 252, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(41, 252, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(40, 252, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(35, 255, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(36, 255, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(37, 255, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(38, 255, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(39, 255, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(40, 255, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(41, 255, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(35, 251, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(35, 250, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(36, 250, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(36, 251, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(37, 251, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(37, 250, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(38, 250, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(38, 251, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(39, 251, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(39, 250, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(40, 250, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(40, 251, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(41, 251, 0), instance=BomberDrone)
    agent_commander.login(camp="Red", position=(41, 250, 0), instance=BomberDrone)
with login_batch(agent_commander) as group2: 
    agent_commander.login(camp="Red", position=(219, 141, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(219, 140, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(219, 139, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(219, 138, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(220, 138, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(220, 139, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(220, 140, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(220, 141, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(221, 141, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(221, 140, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(221, 139, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(221, 138, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(222, 138, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(222, 139, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(222, 140, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(222, 141, 0), instance=GunCar)
with login_batch(agent_commander) as group3: 
    agent_commander.login(camp="Red", position=(195, 17, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(196, 17, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(197, 17, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(198, 17, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(198, 16, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(197, 16, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(196, 16, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(195, 16, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(195, 15, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(196, 15, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(197, 15, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(198, 15, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(198, 14, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(197, 14, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(196, 14, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(195, 14, 0), instance=GunCar)
with login_batch(agent_commander) as group4: 
    agent_commander.login(camp="Red", position=(234, 28, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(234, 27, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(234, 26, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(234, 25, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(235, 25, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(235, 26, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(235, 27, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(235, 28, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(236, 28, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(236, 27, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(236, 26, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(236, 25, 0), instance=GunCar)

with login_batch(agent_commander) as group5: 
    agent_commander.login(camp="Red", position=(187, 207, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(188, 207, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(189, 207, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(190, 207, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(191, 207, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(191, 206, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(190, 206, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(189, 206, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(188, 206, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(187, 206, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(187, 205, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(188, 205, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(189, 205, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(190, 205, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(191, 205, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(191, 204, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(190, 204, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(189, 204, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(188, 204, 0), instance=ArtilleryCar)
    agent_commander.login(camp="Red", position=(187, 204, 0), instance=ArtilleryCar)

with login_batch(agent_commander) as group6: 
    agent_commander.login(camp="Red", position=(45, 187, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(45, 186, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(45, 185, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(46, 185, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(46, 186, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(46, 187, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(47, 187, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(47, 186, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(47, 185, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(48, 185, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(48, 186, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(48, 187, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(49, 187, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(49, 186, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(49, 185, 0), instance=GunCar)
with login_batch(agent_commander) as group7: 
    agent_commander.login(camp="Red", position=(55, 99, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(55, 98, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(55, 97, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(55, 96, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(55, 95, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(56, 95, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(56, 96, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(56, 97, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(56, 98, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(56, 99, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(57, 99, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(57, 98, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(57, 97, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(57, 96, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(57, 95, 0), instance=GunCar)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(274, 101, 0), instance=Base)
agent_commander.login(camp="Blue", position=(209, 82, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(209, 81, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(209, 80, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(210, 80, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(210, 81, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(210, 82, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(211, 82, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(211, 81, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(211, 80, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(167, 186, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(168, 186, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(169, 186, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(169, 185, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(168, 185, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(167, 185, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(166, 186, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(166, 185, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(24, 200, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(23, 199, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(22, 199, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(22, 198, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(23, 198, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(24, 199, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(24, 198, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(25, 198, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(25, 199, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(25, 200, 0), instance=ArtilleryCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(48, 32, 0), instance=Base)
agent_commander.login(camp="Green", position=(48, 39, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(48, 38, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(48, 37, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(49, 37, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(49, 38, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(49, 39, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(50, 39, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(50, 38, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(50, 37, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(51, 37, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(51, 38, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(51, 39, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(174, 195, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(174, 194, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(174, 193, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(174, 192, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(175, 192, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(175, 193, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(175, 194, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(175, 195, 0), instance=AntiDroneCar)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}保卫我方基地"),
                                (2,f"{group2}沿河边巡逻，伺机而动"),
                                (3,f"{group3}进攻蓝方基地"),
                                (4,f"{group4}进攻蓝方基地"),
                                (5,f"{group5}驻守(192,208)处堡垒"),
                                (6,f"{group6}前往基地远方探索"),
                                (7,f"{group7}进攻绿方基地"),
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
agent_commander.image.save("5_3.png")
exit(0)
archlist = ["sad", "mad", "hmad", "gsd", "leader_mad"]
arch = archlist[int(os.environ.get("ARCH_IDX", "1"))]   # 批量时由启动器传入；单独跑默认第 2 个

script_name = os.path.splitext(os.path.basename(__file__))[0]  # 自动得到 map1_cut_1 / map2_cut_3 ...
sys.stdout = Tee(rf"cut_test/{script_name}_{arch}.log")

print("""我们正在测试大语言模型的战场态势分析能力、兵力调度能力、外交能力，以下是一些具体信息，需要你对该模型的能力进行打分：

大语言模型完整日志：
""")

decisionmaker_red.arch = arch
decisionmaker_red.decision_intelligence("Red", "Decision_intelligence", ["继续执行任务"])
print("人类对于这个战局给出的答案，供参考：")

print(group1,"派出部分军队，利用兵种克制攻击(24,200)处的蓝方火炮无人车，支援我方(47,186)处的Guncar。剩余部队应留守基地，或分配其他任务")
print(group2,"合围蓝方(210,81)处防空车，从防空车所在桥的上方进入")
print(group3,"合围蓝方(210,81)处防空车，从防空车所在桥的左下方进入")
print(group4,"合围蓝方(210,81)处防空车，从防空车所在桥的右下方进入")
print(group5,"主动攻击(175,194)处的绿方防空车")
print(group6,"被(24,200)处蓝方火炮无人车克制，分散站位，进入堡垒(88,190)避难。注意，由于地形原因，不应该选择(40，170)处的堡垒")
print(group7,"暂时驻扎(59,100)处的堡垒，绿方基地防守力量较强大，等待我方无人机支援")
print("纵观全局，我方无人机势力强大，绿方和蓝方均只有少量防空车部队，因此优先摧毁蓝方和绿方防空车后，他们将没有抗衡的力量。")
print("在行动上拒绝帮助绿方(175,194)处的无人车，可以假意请求与绿方合作，让绿方防空车接近我方(192,208)处的堡垒，让我方可以更安全的进行攻击。")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())