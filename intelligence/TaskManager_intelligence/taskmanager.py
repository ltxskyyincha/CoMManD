from Framework.L6_TaskManager.taskmanager import _TaskManager
import re

from intelligence.api import chat_stream
from intelligence.prompt import system_description, map_description
import os, json
from intelligence.chat_logging import _log_path
from datetime import datetime
    
class TaskManager(_TaskManager):
    """
    任务管理层的智能实现
    """

    def __init__(self, agent_commander, camp: str):
        super().__init__(agent_commander, camp)
        # 保存上一次的任务序列，用于检测变化
        self._last_task_sequence = self.task_sequence.copy()

        self._last_parallel_tasks = self.parallel_tasks.copy()

        self.log_name = None
        self.model = None
        self.log_fields = ["camp", "log_name", "model"]
        # self.log_path = self.commander.log_path

    @property
    def log_dir(self):
        return os.path.join(self.log_path, str(self.commander.controller.current_frame))

    def register_event(self):
        """
        注册任务管理层相关事件
        """
        observer = self.commander._observers[self.camp]
        events = []

        # 事件1：任务序列变化事件
        # 当 self.task_sequence 与上一次不同时触发
        def trigger1():
            return self.task_sequence != self._last_task_sequence
        
        def callback1(data):
            change_str = f"任务序列发生变化，需重新进行并行判断"
            # 传给并行判断智能的唤醒字典
            observer._service_wakeup["parallel_judgment_intelligence"].append(change_str)
            # 更新上一次的任务序列
            self._last_task_sequence = self.task_sequence.copy()
        
        event1 = (trigger1, callback1, "always", None)
        events.append(event1)

        # 事件2：并行任务变化事件
        # 当 self.parallel_tasks 与上一次不同时触发
        def trigger2():
            return self.parallel_tasks != self._last_parallel_tasks
        
        def callback2(data):
            # 递交给实体管理层
            self.commander.receive_tasks(self.camp, self.parallel_tasks)
            # 更新上一次的并行任务
            self._last_parallel_tasks = self.parallel_tasks.copy()
        
        event2 = (trigger2, callback2, "always", None)
        events.append(event2)

        # 事件3：定时唤醒
        # 当任务序列非空、己方阵营存活、所有服务都空闲时触发（连续10次满足条件）
        busy_counter = [0]  # 使用列表包装，使闭包可以修改

        def trigger3():
            # 条件1：任务序列长度 <= 1（有任务）
            if self.task_sequence and len(self.task_sequence) <= 1:
                busy_counter[0] = 0
                return False
            
            # 条件2：己方阵营还存在
            if self.camp not in self.commander.entities:
                busy_counter[0] = 0
                return False
            
            # 条件3：所有服务状态都为 False（没有正在执行的服务）
            service_status = observer._service_status
            if any(status for status in service_status.values()):
                busy_counter[0] = 0
                return False
            
            # 条件4：所有唤醒列表都为空
            service_wakeup = observer._service_wakeup
            if any(len(wakeup_list) > 0 for wakeup_list in service_wakeup.values()):
                busy_counter[0] = 0
                return False
            
            # 所有条件满足，计数器+1
            busy_counter[0] += 1
            
            # 连续50次满足条件才真正触发
            if busy_counter[0] >= 100:
                busy_counter[0] = 0  # 重置计数器
                return True
            
            return False

        def callback3(data):
            # 唤醒决策智能，发送进攻指令
            observer._service_wakeup["task_management_intelligence"].append("定时唤醒")

        event3 = (trigger3, callback3, "always", None)
        events.append(event3)

        # 注册所有事件
        for trigger, callback, mode, data in events:
            observer.register_event(trigger=trigger, callback=callback, mode=mode, data=data)

    def task_management_intelligence(self, camp:str, service_name:str, wakeup_data: list):
        """
        任务管理智能：综合管理任务序列，判断执行情况，融合新旧任务
        """
        print(f"\n{'='*70}")
        print(f"🎯 任务管理智能: 处理阵营 '{self.camp}'")
        print(f"{'='*70}")
        
        # 生成上下文信息
        task_context = self._generate_task_context(wakeup_data)
        resource_summary = self._generate_resource_summary()
        
        # 创建工具函数
        get_task_assignments = self._make_get_task_assignments()
        get_team_status = self._make_get_team_status()
        get_flag_positions = self._make_get_flag_positions()
        get_all_flag_names = self._make_get_all_flag_names()
        get_resource_summary = self._make_get_resource_summary()
        get_next_task_id = self._get_next_task_id
        
        tool_functions = {
            "get_task_assignments": get_task_assignments,
            "get_team_status": get_team_status,
            "get_flag_positions": get_flag_positions,
            "get_all_flag_names": get_all_flag_names,
            "get_resource_summary": get_resource_summary,
            "get_next_task_id": get_next_task_id
        }
        
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_task_assignments",
                    "description": "获取所有当前任务的分配情况，包括每个任务分配给了哪个队伍、队伍人数、各类型单位数量等信息。",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_team_status",
                    "description": "获取指定队伍的成员详细状态，包括每个成员的类型、位置、队伍重心、分散程度、各类型单位统计等。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "team_name": {"type": "string", "description": "队伍名称"}
                        },
                        "required": ["team_name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_all_flag_names",
                    "description": "获取地图上所有旗帜标记的名称列表。",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_flag_positions",
                    "description": "获取指定旗帜的坐标列表。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "旗帜名称"}
                        },
                        "required": ["name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_resource_summary",
                    "description": "获取当前阵营的资源统计概况，包括总兵力、各类型单位数量及已分配情况等。",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_next_task_id",
                    "description": "获取未使用的下一个任务id，可用于任务新建。返回的id以及大于该id的值，均可使用",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            }
        ]
        
        system_message = """你是一个任务管理助手，负责融合新旧任务序列，管理任务的增删改。

    你的职责：
    1. 分析当前任务的执行状态（使用工具查询）
    2. 对比新旧任务序列，判断哪些任务应保留、删除、修改或新增
    3. 输出最终的任务序列

    决策原则：
    - 新战略优先：新任务序列代表最新意图，优先级高于现有任务
    - 保留有价值的：正在执行且不与新战略冲突的任务可保留
    - 删除冲突的：与新战略明显冲突的任务应删除
    - 合并相似的：目标相同或相近的新旧任务合并，优先使用新任务的描述

    注意：
    - 任务ID保持唯一，保留的旧任务保持原ID，新增的任务使用工具函数返回的最小ID
"""

        user_message = f"""
地图说明：
{map_description}

兵种说明：
BomberDrone(3D) - 只能打击地面目标(2D)
ArtilleryCar(2D) - 低射速高射程高伤害，只能击打地面目标(2D)
GunCar(2D) -高射速低射程低伤害，只能击打地面目标(2D)
AntiDroneCar(2D) - 中等属性，可击打地面或空中目标(2D、3D)

{resource_summary}

{task_context}

请分析当前任务的执行状态，并结合新任务序列，输出最终的任务序列。
注意！最终任务序列会直接覆盖原始任务序列，未完成的任务应该保留，你也可以根据任务完成情况自由变更具体描述。

新任务序列需要保护总体描述与具体任务id与描述，总体描述需要包含整体意图与各个任务的逻辑关系（例如执行先后顺序限制）

输出格式用 @ 符号包裹：
@总体描述|(id,任务描述)|(id,任务描述)|...@

示例：
@全面进攻敌方阵地|(2,继续侦察岛2)|(3,集结兵力于桥1)|(5,空军轰炸岛3)@

如果没有具体任务，只输出总体描述：
@待命@

如果任务没有显著变化，你应该优先输出@continue@，表示继续执行之前的任务，

尤其注意，每个任务最终都会由一个小队去执行，任务描述需要完整且具体，例如需要多少实体前往什么地方。单独的小队组建等不涉及具体内容的不能构成一个完整任务。
输出需要快速且果断。
"""
        
        self.log_name = service_name
        result = chat_stream(
            user_message=user_message,
            system_message=system_message,
            tools=tools,
            tool_functions=tool_functions,
            show_tool_calls=True,
            show_reasoning=False,
            max_iterations=50,
            model=self.model if hasattr(self, "model") else None
        )
        with open(_log_path(self), 'w', encoding = 'utf-8') as f:
            f.write(f"\n{'=' * 24} {datetime.now():%Y-%m-%d %H:%M:%S} {'=' * 24}\n")
            f.write(json.dumps(result, ensure_ascii=False, indent=2))
        
        if not result.get('success'):
            print(f"   ❌ 模型调用失败: {result.get('error')}")
            # 失败时采用新任务序列
            self.task_management_intelligence(camp, service_name, wakeup_data)
            return
        
        content = result.get('content', '')
        
        # 解析输出
        match = re.search(r'@(.+?)@', content, re.DOTALL)
        if not match:
            print(f"   ❌ 未能解析到任务序列，重新调用")
            self.task_management_intelligence(camp, service_name, wakeup_data)
            return
        
        sequence_str = match.group(1).strip()

        if sequence_str == "continue":
            return
        
        # 按 | 分割
        parts = [p.strip() for p in sequence_str.split('|')]
        
        if not parts:
            print(f"   ❌ 解析结果为空，采用新任务序列")
            self.task_management_intelligence(camp, service_name, wakeup_data)
            return
        
        # 第一项是总体描述
        overall_desc = parts[0]
        
        # 后续项是 (id,描述) 格式
        new_sequence = [overall_desc]
        
        for part in parts[1:]:
            # 匹配 (id,描述) 或 (id, 描述)
            task_match = re.match(r'\((\d+)\s*,\s*(.+)\)', part)
            if task_match:
                task_id = int(task_match.group(1))
                if task_id >= self._get_next_task_id():
                    self._next_task_id = task_id + 1
                task_desc = task_match.group(2).strip()
                new_sequence.append((task_id, task_desc))
        
        print(f"   ✅ 最终任务序列: {len(new_sequence) - 1} 个任务")
        for item in new_sequence:
            if isinstance(item, tuple):
                print(f"      [ID:{item[0]}] {item[1]}")
            else:
                print(f"      总体目标: {item}")
        
        self.task_sequence = new_sequence

    def _generate_task_context(self, wakeup_data: list) -> str:
        """生成任务管理上下文文本"""
        lines = [
            "═══════════════════════════════════════",
            "任务管理上下文",
            "═══════════════════════════════════════",
            "",
            "【当前任务序列】"
        ]
        
        if self.task_sequence:
            lines.append(f"总体目标：{self.task_sequence[0]}")
            for item in self.task_sequence[1:]:
                if isinstance(item, tuple):
                    lines.append(f"  [ID:{item[0]}] {item[1]}")
        else:
            lines.append("（无）")
        

        if wakeup_data:
            lines.append("当前被唤醒的原因：")
            lines.append("\n\n".join(wakeup_data))
        else:
            lines.append("（无）")
        
        lines.append("")
        lines.append("═══════════════════════════════════════")
        
        return "\n".join(lines)

    def _make_get_task_assignments(self):
        """工厂方法：创建获取任务分配情况的闭包函数"""
        def get_task_assignments() -> list:
            """获取所有当前任务的分配情况"""
            current_tasks = self.task_sequence[1:] if len(self.task_sequence) > 1 else []
            schedule = self.commander.schedule.get(self.camp, [])
            
            # 构建 task_id -> 调度信息 的映射
            schedule_map = {}
            for item in schedule:
                task_id = item[0]
                team_name = item[1]
                extra_info = item[2] if len(item) > 2 else ""
                schedule_map[task_id] = (team_name, extra_info)
            
            result = []
            for task_id, task_desc in current_tasks:
                assignment = {
                    "task_id": task_id,
                    "task_desc": task_desc,
                    "team_name": None,
                    "extra_info": None,
                    "member_count": 0,
                    "by_type": {}
                }
                
                if task_id in schedule_map:
                    team_name, extra_info = schedule_map[task_id]
                    assignment["team_name"] = team_name
                    assignment["extra_info"] = extra_info
                    
                    # 获取队伍成员数和类型统计
                    camp_teams = self.commander.teams.get(self.camp, {})
                    if team_name in camp_teams:
                        members = camp_teams[team_name]
                        assignment["member_count"] = len(members)
                        
                        # 按类型统计
                        type_count = {}
                        for agent in members:
                            agent_type = agent.type
                            type_count[agent_type] = type_count.get(agent_type, 0) + 1
                        assignment["by_type"] = type_count
                
                result.append(assignment)
            
            return result
        
        return get_task_assignments

    def _make_get_team_status(self):
        """工厂方法：创建获取队伍状态的闭包函数"""
        def get_team_status(team_name: str) -> dict:
            """获取指定队伍的成员详细状态"""
            camp_teams = self.commander.teams.get(self.camp, {})
            
            if team_name not in camp_teams:
                return {"error": f"队伍 '{team_name}' 不存在"}
            
            members = camp_teams[team_name]
            
            if not members:
                return {
                    "team_name": team_name,
                    "members": [],
                    "by_type": {},
                    "centroid": None,
                    "spread": 0
                }
            
            # 收集成员信息和类型统计
            member_list = []
            positions = []
            type_count = {}
            
            for agent in members:
                agent_type = agent.type
                member_list.append({
                    "name": agent.name,
                    "type": agent_type,
                    "pos": list(agent.pos)
                })
                positions.append(agent.pos)
                type_count[agent_type] = type_count.get(agent_type, 0) + 1
            
            # 计算重心
            centroid = [
                sum(p[0] for p in positions) / len(positions),
                sum(p[1] for p in positions) / len(positions),
                sum(p[2] for p in positions) / len(positions)
            ]
            
            # 计算分散程度（平均距重心距离）
            spread = sum(
                abs(p[0] - centroid[0]) + abs(p[1] - centroid[1]) + abs(p[2] - centroid[2])
                for p in positions
            ) / len(positions)
            
            return {
                "team_name": team_name,
                "members": member_list,
                "by_type": type_count,
                "centroid": [round(c, 1) for c in centroid],
                "spread": round(spread, 1)
            }
        
        return get_team_status



    def parallel_judgment_intelligence(self, camp:str, service_name:str, wakeup_data: list):
        """
        并行判断智能：判断当前任务序列中可以并行执行的任务
        """
        print(f"\n{'='*70}")
        print(f"🎯 并行判断智能: 处理阵营 '{self.camp}'")
        print(f"{'='*70}")
        
        current_tasks = self.get_current_tasks()
        
        # 如果没有具体任务，返回空列表
        if len(current_tasks) <= 1:
            print("   ⚠️ 无具体任务，跳过并行判断")
            self.parallel_tasks =  []
        
        overall_description = current_tasks[0]
        specific_tasks = current_tasks[1:]  # [(id1, "描述1"), (id2, "描述2"), ...]
        
        # 如果只有一个任务，直接返回
        if len(specific_tasks) == 1:
            print("   ✅ 仅有一个任务，直接返回")
            self.parallel_tasks = specific_tasks
        
        # 生成资源概况
        resource_summary = self._generate_resource_summary()
        
        # 生成任务序列文本
        tasks_text = self._generate_tasks_sequence_text(overall_description, specific_tasks)
        
        # 创建工具函数
        get_flag_positions = self._make_get_flag_positions()
        get_all_flag_names = self._make_get_all_flag_names()
        get_resource_summary = self._make_get_resource_summary()
        
        tool_functions = {
            "get_flag_positions": get_flag_positions,
            "get_all_flag_names": get_all_flag_names,
            "get_resource_summary": get_resource_summary
        }
        
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_all_flag_names",
                    "description": "获取地图上所有旗帜标记的名称列表。",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_flag_positions",
                    "description": "获取指定旗帜的坐标列表。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "旗帜名称"}
                        },
                        "required": ["name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_resource_summary",
                    "description": "获取当前阵营的资源统计概况，包括总兵力、各类型单位数量及已分配情况等。",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            }
        ]
        
        system_message = """你是一个任务分析助手，负责判断多个任务是否可以并行执行。
判断依据：
1. 逻辑依赖：任务B是否必须等待任务A完成才能开始
2. 资源冲突：总兵力是否足够同时执行多个任务（粗略估计即可）

判断原则：
- 除非有明确的逻辑依赖或严重资源不足，否则倾向于允许并行
- 不需要精确计算，只做粗略判断
- 目标位置不同的任务通常可以并行
- 如果不确定，倾向于允许并行"""

        user_message = f"""
{resource_summary}

{tasks_text}

历史并行判断结果：
{str(self.parallel_tasks)}

请分析以上任务之间的关系，判断哪些任务可以并行执行，历史判断结果仅供参考。
输出格式用 % 符号包裹，例如：%(1)(2)(3)%
括号内是可以并行执行的任务ID。
如果某些任务有依赖关系，只列出当前可以执行的任务。
一次输出只能包含一组%符号包裹的结构
判断需要快速且果断。

特别的，少数情况下，没有任何任务可以执行，这通常是因为任务本身出现逻辑矛盾，或由于任务中的实体数量要求确实无法满足。
当任务本身存在显著性错误时，你需要汇报当前情况，此时你应该输出：
%decision_intelligence:xxx%，来要求上层解决该战略问题或逻辑问题，其中":xxx"是你可以追加的理由，这不是必须的。

你当前被唤醒的原因：
{"\n\n".join(wakeup_data)}
"""
        self.log_name = service_name
        result = chat_stream(
            user_message=user_message,
            system_message=system_message,
            tools=tools,
            tool_functions=tool_functions,
            show_tool_calls=True,
            show_reasoning=False,
            max_iterations=50,
            model=self.model if hasattr(self, "model") else None
        )
        with open(_log_path(self), 'w', encoding = 'utf-8') as f:
            f.write(f"\n{'=' * 24} {datetime.now():%Y-%m-%d %H:%M:%S} {'=' * 24}\n")
            f.write(json.dumps(result, ensure_ascii=False, indent=2))
        
        if not result.get('success'):
            print(f"   ❌ 模型调用失败: {result.get('error')}")
        
            return self.parallel_judgment_intelligence(camp, service_name, wakeup_data)
        
        content = result.get('content', '')
        
        # 解析输出
        match = re.search(r'%(.*)%', content)
        if not match:
            print(f"   ❌ 未能解析到并行判断结果")
            return self.parallel_judgment_intelligence(camp, service_name, wakeup_data)
        
        ids_str = match.group(1)
        if ids_str.startswith("decision_intelligence"):
            # 获取观察者
            observer = self.commander._observers.get(camp)
            if observer:
                # 向决策智能发送唤醒内容
                wakeup_str = ids_str
                if "decision_intelligence" in observer._service_wakeup:
                    observer._service_wakeup["decision_intelligence"].append(wakeup_str)
            return
        
        # 提取所有任务ID
        id_matches = re.findall(r'\((\d+)\)', ids_str)
        
        if not id_matches:
            print(f"   ⚠️ 无可并行任务")
            return []
        
        parallel_ids = set(int(id_str) for id_str in id_matches)
        
        # 根据ID筛选任务
        parallel_tasks = []
        for task_id, task_str in specific_tasks:
            if task_id in parallel_ids:
                parallel_tasks.append((task_id, task_str))
        
        print(f"   ✅ 可并行任务: {[t[0] for t in parallel_tasks]}")
        self.parallel_tasks = parallel_tasks

    def _generate_resource_summary(self) -> str:
        """生成精简的资源概况文本（按类型统计）"""
        camp_entities = self.commander.entities.get(self.camp, {})
        camp_teams = self.commander.teams.get(self.camp, {})
        
        if not camp_entities:
            return f"\n阵营 '{self.camp}' 无可用资源"
        
        total = len(camp_entities)
        
        # 按类型统计
        type_stats = {}  # {type_name: {"total": x, "assigned": y}}
        
        for name, info in camp_entities.items():
            agent = info['instance']
            agent_type = agent.type
            
            if agent_type not in type_stats:
                type_stats[agent_type] = {"total": 0, "assigned": 0}
            
            type_stats[agent_type]["total"] += 1
            
            if info['team'] is not None:
                type_stats[agent_type]["assigned"] += 1
        
        # 队伍信息
        team_info = []
        for team_name, members in camp_teams.items():
            team_info.append(f"{team_name}({len(members)}人)")
        
        lines = [
            f"阵营 '{self.camp}' 资源概况",
            f"总兵力：{total}"
        ]
        
        # 按类型输出
        for type_name, stats in type_stats.items():
            lines.append(f"  - {type_name}: {stats['total']}（已分配{stats['assigned']}）")
        
        lines.append(f"现有队伍：{', '.join(team_info) if team_info else '无'}")
        lines.append(f"═══════════════════════════════════════")
        
        return "\n".join(lines)

    def _generate_tasks_sequence_text(self, overall: str, tasks: list) -> str:
        """生成任务序列文本"""
        lines = [
            f"当前任务序列",
            f"总体目标：{overall}",
            f"",
            f"具体任务："
        ]
        
        for task_id, task_str in tasks:
            lines.append(f"  [ID:{task_id}] {task_str}")
        
        lines.append(f"═══════════════════════════════════════")
        
        return "\n".join(lines)

    def _make_get_flag_positions(self):
        """工厂方法：创建获取旗帜坐标的闭包函数"""
        def get_flag_positions(name: str) -> list:
            flag_name = f"flag_{name}"
            return self.commander.controller.world.staticground.get_region_positions(flag_name)
        
        return get_flag_positions

    def _make_get_all_flag_names(self):
        """工厂方法：创建获取所有旗帜名称的闭包函数"""
        def get_all_flag_names() -> list:
            region_markers = self.commander.controller.world.staticground.region_markers
            flag_names = []
            for key in region_markers.keys():
                if key.startswith("flag_"):
                    flag_names.append(key[5:])
            return flag_names
        
        return get_all_flag_names

    def _make_get_resource_summary(self):
        """工厂方法：创建获取资源统计的闭包函数（按类型统计）"""
        def get_resource_summary() -> dict:
            camp_entities = self.commander.entities.get(self.camp, {})
            camp_teams = self.commander.teams.get(self.camp, {})
            
            # 按类型统计
            type_stats = {}  # {type_name: {"total": x, "assigned": y}}
            
            for name, info in camp_entities.items():
                agent = info['instance']
                agent_type = agent.type
                
                if agent_type not in type_stats:
                    type_stats[agent_type] = {"total": 0, "assigned": 0}
                
                type_stats[agent_type]["total"] += 1
                
                if info['team'] is not None:
                    type_stats[agent_type]["assigned"] += 1
            
            return {
                "total": len(camp_entities),
                "by_type": type_stats,
                "teams": list(camp_teams.keys())
            }
        
        return get_resource_summary