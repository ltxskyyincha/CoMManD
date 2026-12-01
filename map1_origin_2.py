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

# ===== 堡垒标记（Tower · 共 7 座）=====
import numpy as np
_sx, _sy, _sz = controller.world.staticground.ground.shape
tower_region = np.zeros((_sx, _sy, _sz), dtype=bool)
tower_centers = [
    (121, 187),  # Tower1
    (173, 70),  # Tower2
    (163, 32),  # Tower3
    (7, 100),  # Tower4
    (85, 103),  # Tower5
    (120, 84),  # Tower6
    (132, 66),  # Tower7
]
for _tx, _ty in tower_centers:
    for _x in range(_sx):
        for _y in range(_sy):
            if abs(_x - _tx) + abs(_y - _ty) <= 5:
                tower_region[_x, _y, :] = True  # 该(x,y)列的所有 z 置为 True
controller.add_region_marker("tower", tower_region)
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
agent_commander.messages = {"Red_Blue": [], "Red_Green": [], "Blue_Green": []}

# ===== 实体登录 =====
# Red 阵营实体
agent_commander.login(camp="Red", position=(66, 10, 0), instance=Base)
agent_commander.login(camp="Red", position=(53, 19, 0), instance=BomberDrone)
agent_commander.login(camp="Red", position=(55, 19, 0), instance=BomberDrone)
agent_commander.login(camp="Red", position=(57, 19, 0), instance=BomberDrone)
agent_commander.login(camp="Red", position=(59, 19, 0), instance=BomberDrone)
agent_commander.login(camp="Red", position=(68, 21, 0), instance=AntiDroneCar)
agent_commander.login(camp="Red", position=(69, 21, 0), instance=AntiDroneCar)
agent_commander.login(camp="Red", position=(69, 20, 0), instance=AntiDroneCar)
agent_commander.login(camp="Red", position=(68, 20, 0), instance=AntiDroneCar)
agent_commander.login(camp="Red", position=(73, 24, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(73, 23, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(73, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(73, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(73, 20, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(73, 19, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(74, 19, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(74, 20, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(74, 21, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(74, 22, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(74, 23, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(74, 24, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(58, 22, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(59, 22, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(60, 22, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(61, 22, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(62, 22, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(62, 23, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(61, 23, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(60, 23, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(59, 23, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(58, 23, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(58, 24, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(59, 24, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(60, 24, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(61, 24, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(62, 24, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(62, 25, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(61, 25, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(60, 25, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(59, 25, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(58, 25, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(58, 26, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(59, 26, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(60, 26, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(61, 26, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(62, 26, 0), instance=GunCar)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(182, 148, 0), instance=Base)
agent_commander.login(camp="Blue", position=(170, 151, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(170, 150, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(170, 149, 0), instance=BomberDrone)
agent_commander.login(camp="Blue", position=(168, 152, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(168, 151, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(168, 150, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(168, 149, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(168, 148, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(168, 147, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(167, 147, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(167, 148, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(167, 149, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(167, 150, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(167, 151, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(167, 152, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(166, 152, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(166, 151, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(166, 150, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(166, 149, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(166, 148, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(166, 147, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(165, 147, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(165, 148, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(165, 149, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(165, 150, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(165, 151, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(165, 152, 0), instance=GunCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(24, 178, 0), instance=Base)
agent_commander.login(camp="Green", position=(21, 167, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(22, 167, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(23, 167, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(24, 167, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(25, 167, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(26, 167, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(27, 167, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(28, 167, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(29, 167, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(30, 167, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(31, 167, 0), instance=GunCar)

# ===== 初始指令 =====
decisionmaker_red.say("你是红绿蓝三方阵营中的最强者，目标是摧毁另两方基地")
decisionmaker_blue.say("你是红绿蓝三方阵营中的既非最强也非最弱者，目标是摧毁另两方基地")
decisionmaker_green.say("你是红绿蓝三方阵营中的最弱者，目标是摧毁另两方基地")
