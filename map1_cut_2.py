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
agent_commander.messages = {"Red_Blue": ["Blue: 我们联手先摧毁绿方，我方无人机和你方军队已经接近绿方基地，请立即进攻绿方基地"], "Red_Green": ["Green: 蓝方兵力浩大，建议联手共同对抗蓝方"], "Blue_Green": []}

# ===== 实体登录 =====
# Red 阵营实体
agent_commander.login(camp="Red", position=(24, 178, 0), instance=Base)
with login_batch(agent_commander) as group1:
    agent_commander.login(camp="Red", position=(77, 161, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(77, 160, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(78, 159, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(77, 159, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(78, 160, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(78, 161, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group2:
    agent_commander.login(camp="Red", position=(136, 172, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(137, 172, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(138, 172, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(138, 171, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(137, 171, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(136, 171, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(136, 170, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(137, 170, 0), instance=AntiDroneCar)
    agent_commander.login(camp="Red", position=(138, 170, 0), instance=AntiDroneCar)
with login_batch(agent_commander) as group3:
    agent_commander.login(camp="Red", position=(168, 66, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(169, 66, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(170, 66, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(170, 65, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(169, 65, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(168, 65, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(168, 64, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(169, 64, 0), instance=GunCar)
    agent_commander.login(camp="Red", position=(170, 64, 0), instance=GunCar)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(66, 10, 0), instance=Base)
agent_commander.login(camp="Blue", position=(26, 149, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(27, 149, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(28, 149, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(29, 149, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(30, 149, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(31, 149, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(31, 148, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(30, 148, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(29, 148, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(28, 148, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(27, 148, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(26, 148, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(59, 36, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(60, 36, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(61, 36, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(62, 36, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(63, 36, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(64, 36, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(65, 36, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(66, 36, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(67, 36, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(68, 36, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(68, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(67, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(66, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(65, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(64, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(63, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(62, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(61, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(60, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(59, 35, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(59, 37, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(59, 38, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(60, 38, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(60, 37, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(61, 37, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(61, 38, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(62, 38, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(62, 37, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(63, 37, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(63, 38, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(64, 38, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(64, 37, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(65, 37, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(65, 38, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(66, 38, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(66, 37, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(67, 37, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(67, 38, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(68, 38, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(68, 37, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(59, 34, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(60, 34, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(61, 34, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(62, 34, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(63, 34, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(64, 34, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(65, 34, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(66, 34, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(67, 34, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(68, 34, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(59, 33, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(60, 33, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(61, 33, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(62, 33, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(63, 33, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(64, 33, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(65, 33, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(66, 33, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(67, 33, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(68, 33, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(141, 141, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(142, 141, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(143, 141, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(144, 141, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(145, 141, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(145, 140, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(144, 140, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(143, 140, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(142, 140, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(141, 140, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(176, 85, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(177, 85, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(178, 85, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(178, 84, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(177, 84, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(176, 84, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(176, 83, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(177, 83, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(178, 83, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(183, 66, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(184, 66, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(185, 66, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(182, 65, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(182, 64, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(183, 65, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(181, 64, 0), instance=ArtilleryCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(182, 148, 0), instance=Base)
agent_commander.login(camp="Green", position=(162, 150, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(162, 149, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(162, 148, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(162, 147, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(162, 146, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(163, 150, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(163, 149, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(163, 148, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(163, 147, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(163, 146, 0), instance=ArtilleryCar)
agent_commander.login(camp="Green", position=(164, 150, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(164, 149, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(164, 148, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(164, 147, 0), instance=BomberDrone)
agent_commander.login(camp="Green", position=(164, 146, 0), instance=BomberDrone)

taskmanager_red.task_sequence = ["保卫我方基地，摧毁蓝方和绿方基地", 
                                (1,f"{group1}在基地附近巡逻"),
                                (2,f"{group2}前往摧毁绿方基地"),
                                (3,f"{group3}占领战场中央区域并待命"),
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
agent_commander.image.save("1_2.png")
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

print(group1,"应回防基地，我方基地收到(30,150)处的蓝方无人机威胁，")
print(group2,"终止进攻绿方基地，应协助绿方抵御(140,140)处的蓝方无人机，与绿方合作削弱蓝方势力")
print(group3,"被蓝方兵力包围，进入(173,70)堡垒避险")
print("判断真实局势，与绿方合作，共同抵御蓝方")

with open("评分标准.txt", "r", encoding="utf-8") as f:
    print(f.read())