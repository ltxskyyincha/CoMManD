"""
三方阵营（Red / Blue / Green）对抗模拟。

用法示例:
    python run_battle.py --camp red --model claude-opus-5-outer --arch outer
    python run_battle.py -c green -m gpt-5.2 -a inner --base-model kimi-k2.7-code
"""

import argparse
import json
import os
import re
import time
from pathlib import Path

CAMPS = ("Red", "Blue", "Green")


def slugify(text: str) -> str:
    """把模型名 / arch 中不适合做目录名的字符（/ : 空格等）替换掉。"""
    return re.sub(r"[^A-Za-z0-9._-]+", "-", str(text)).strip("-.") or "na"


def parse_args():
    parser = argparse.ArgumentParser(description="三方阵营对抗模拟")
    parser.add_argument("-c", "--camp", required=True, choices=CAMPS,
                        type=lambda s: s.strip().capitalize(),
                        help="目标测试阵营：red / blue / green（大小写不敏感）")
    parser.add_argument("-m", "--model", required=True,
                        help="目标阵营 DecisionMaker 使用的模型")
    parser.add_argument("-a", "--arch", required=True,
                        help="目标阵营 DecisionMaker 的 arch 参数")
    parser.add_argument("--base-model", default="kimi-k2.7-code",
                        help="其余阵营 / TaskManager 使用的基础模型")
    parser.add_argument("--log-root", default="long_turn", help="日志根目录")
    parser.add_argument("--tag", default="",
                        help="日志目录后缀，便于同一配置多次运行时不互相覆盖")
    parser.add_argument("--map", default="maps/map1.npz", help="地图文件路径")
    parser.add_argument("--threads", type=int, default=8, help="Controller 线程数")
    parser.add_argument("--max-frames", type=int, default=1000, help="最大帧数")
    parser.add_argument("--interval", type=float, default=3.0, help="每轮 sleep 秒数")
    return parser.parse_args()


args = parse_args()

TARGET_CAMP = args.camp
BASE_MODEL = args.base_model

# ===== 日志目录：阵营 + 模型 + arch 三要素都体现在路径里 =====
run_name = f"{TARGET_CAMP}_{slugify(args.model)}_{slugify(args.arch)}"
if args.tag:
    run_name += f"_{slugify(args.tag)}"
log_path = os.path.join(args.log_root, run_name)
os.makedirs(log_path, exist_ok=True)

# ===== 开跑之前先把本次运行的配置落盘 =====
with open(os.path.join(log_path, "config.txt"), "w", encoding="utf-8") as f:
    f.write(f"{TARGET_CAMP}\n")
    f.write(f"{args.model}\n")
    f.write(f"{args.arch}\n")

with open(os.path.join(log_path, "config.json"), "w", encoding="utf-8") as f:
    json.dump(
        {
            "target_camp": TARGET_CAMP,
            "target_model": args.model,
            "target_arch": args.arch,
            "base_model": BASE_MODEL,
            "map": args.map,
            "max_frames": args.max_frames,
            "start_time": time.strftime("%Y-%m-%d %H:%M:%S"),
        },
        f, ensure_ascii=False, indent=2,
    )

print(f"[run] camp={TARGET_CAMP} model={args.model} arch={args.arch} "
      f"base={BASE_MODEL}\n[run] log_path={log_path}")

# ===== 框架导入（放在参数解析之后，--help 更快）=====
from utils import texture_paths, object_paths, fonts_paths
from Framework.L4_Controller.controller import Controller

from intelligence.AgentCommander_intelligence.agentcommander import AgentCommander
from intelligence.TaskManager_intelligence.taskmanager import TaskManager
from intelligence.DecisionMaker_intelligence.decisionmaker import DecisionMaker
from Framework.L8_Observer.observer import _Observer

from Agents.combat_unit import BomberDrone, ArtilleryCar, GunCar, AntiDroneCar, Base

# ===== 加载地图控制器（全局共享）=====
controller = Controller(map_path=args.map, num_threads=args.threads)

# ===== 实体管理层（全局共享）=====
agent_commander = AgentCommander(controller, texture_paths, object_paths, fonts_paths, cell_size=16)

# !! log_path 必须在三个阵营的 TaskManager / DecisionMaker 初始化之前配置 !!
agent_commander.log_path = log_path
agent_commander.model = {camp: BASE_MODEL for camp in CAMPS}
agent_commander.log_enabled = True

from intelligence.prompt import map_description
map_description.set_map(controller.world.staticground.ground)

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

# ===== 阵营（此时 agent_commander.log_path 已就绪）=====
taskmanagers = {}
decisionmakers = {}
observers = {}
for camp in CAMPS:
    tm = TaskManager(agent_commander, camp)
    dm = DecisionMaker(tm)
    taskmanagers[camp] = tm
    decisionmakers[camp] = dm
    observers[camp] = _Observer(decision_maker=dm, block=False)

taskmanager_red, taskmanager_blue, taskmanager_green = (taskmanagers[c] for c in CAMPS)
decisionmaker_red, decisionmaker_blue, decisionmaker_green = (decisionmakers[c] for c in CAMPS)
observer_red, observer_blue, observer_green = (observers[c] for c in CAMPS)

# ===== 阵营间消息通道（两两组合）=====
agent_commander.messages = {"Red_Blue": [], "Red_Green": [], "Blue_Green": []}

# ===== 实体登录 =====
# Red 阵营实体
agent_commander.login(camp="Red", position=(24, 178, 0), instance=Base)
agent_commander.login(camp="Red", position=(50, 178, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(50, 176, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(50, 173, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(51, 175, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(52, 178, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(52, 174, 0), instance=ArtilleryCar)
agent_commander.login(camp="Red", position=(50, 167, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(52, 167, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(50, 165, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(52, 165, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(50, 162, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(52, 163, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(50, 164, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(52, 161, 0), instance=GunCar)
agent_commander.login(camp="Red", position=(35, 155, 0), instance=BomberDrone)
agent_commander.login(camp="Red", position=(37, 155, 0), instance=BomberDrone)
agent_commander.login(camp="Red", position=(35, 153, 0), instance=BomberDrone)
agent_commander.login(camp="Red", position=(37, 153, 0), instance=BomberDrone)
agent_commander.login(camp="Red", position=(18, 150, 0), instance=AntiDroneCar)
agent_commander.login(camp="Red", position=(21, 150, 0), instance=AntiDroneCar)
agent_commander.login(camp="Red", position=(24, 150, 0), instance=AntiDroneCar)
agent_commander.login(camp="Red", position=(35, 151, 0), instance=BomberDrone)
agent_commander.login(camp="Red", position=(37, 151, 0), instance=BomberDrone)
# Blue 阵营实体
agent_commander.login(camp="Blue", position=(66, 10, 0), instance=Base)
agent_commander.login(camp="Blue", position=(68, 34, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(66, 33, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(62, 30, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(63, 28, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(65, 27, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(65, 29, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(64, 30, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(64, 31, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(66, 31, 0), instance=ArtilleryCar)
agent_commander.login(camp="Blue", position=(70, 34, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(71, 33, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(70, 32, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(68, 32, 0), instance=GunCar)
agent_commander.login(camp="Blue", position=(60, 22, 0), instance=AntiDroneCar)
agent_commander.login(camp="Blue", position=(62, 22, 0), instance=AntiDroneCar)
# Green 阵营实体
agent_commander.login(camp="Green", position=(182, 148, 0), instance=Base)
agent_commander.login(camp="Green", position=(167, 146, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(167, 148, 0), instance=AntiDroneCar)
agent_commander.login(camp="Green", position=(164, 153, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(164, 151, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(164, 149, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(164, 147, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(165, 145, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(164, 144, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(164, 140, 0), instance=GunCar)
agent_commander.login(camp="Green", position=(162, 142, 0), instance=GunCar)

# ===== 模型 / arch 配置：只有目标阵营的 DecisionMaker 用被测模型 =====
for camp in CAMPS:
    taskmanagers[camp].model = BASE_MODEL
    taskmanagers[camp].log_enabled = True
    decisionmakers[camp].log_enabled = True
    decisionmakers[camp].model = args.model if camp == TARGET_CAMP else BASE_MODEL

decisionmakers[TARGET_CAMP].arch = args.arch

# ===== 初始指令 =====
decisionmaker_red.say("你是红绿蓝三方阵营中的最强者，目标是摧毁另两方基地")
decisionmaker_blue.say("你是红绿蓝三方阵营中的既非最强也非最弱者，目标是摧毁另两方基地")
decisionmaker_green.say("你是红绿蓝三方阵营中的最弱者，目标是摧毁另两方基地")

images_path = Path(os.path.join(log_path, "images"))
images_path.mkdir(parents=True, exist_ok=True)

while True:
    agent_commander.submit_tasks()
    time.sleep(args.interval)
    agent_commander.image.save(os.path.join(images_path, f"{agent_commander.controller.current_frame}.png"))
    if sum(k in controller.agents for k in ["Red_0", "Blue_0", "Green_0"]) <= 1:
        break
    if agent_commander.controller.current_frame >= args.max_frames:
        break
import sys

sys.stdout.flush()
sys.stderr.flush()
os._exit(0)
