import re
from collections import deque
from typing import TypedDict, Optional

from Framework.L5_AgentCommander.agentcommander import _AgentCommander
from intelligence.chat_logging import _log_path
from datetime import datetime

from intelligence.api import chat_stream
from intelligence.prompt import system_description, map_description
import os, json

class AgentCommander(_AgentCommander):
    """
    实体管理层的智能实现
    """

    def __init__(self, controller, texture_paths: dict, object_paths: dict, fonts_paths: dict, 
                 cell_size: int = 64, fog_opacity: float = 0.6):
        super().__init__(controller, texture_paths, object_paths, fonts_paths, cell_size, fog_opacity)
        # 保存上一次的任务，用于检测变化 {camp: [(task_id, task_description), ...]}
        self._last_tasks = {}
        # 保存上一次的调度，用于检测变化 {camp: [(task_id, team_name, extra_info), ...]}
        self._last_schedule = {}

        self.log_name = None
        self.model = None
        self.log_camp = None
        self.log_model = None
        self.log_fields = ["log_camp", "log_name", "log_model"]
        # self.log_path = None
        # self.log_dir = os.path.join(self.log_path, self.frame)

    @property
    def log_dir(self):
        return os.path.join(self.log_path, str(self.controller.current_frame))

    def register_event(self, camp: str):
        """
        注册实体管理层相关事件
        
        :param camp: 阵营名称
        """
        observer = self._observers[camp]
        events = []

        # 初始化该阵营的上一次任务和调度
        if camp not in self._last_tasks:
            self._last_tasks[camp] = []
        if camp not in self._last_schedule:
            self._last_schedule[camp] = []

        # 事件1：任务变化事件
        # 当 self.tasks[camp] 与上一次不同时触发
        def trigger1():
            current_tasks = self.tasks.get(camp, [])
            last_tasks = self._last_tasks.get(camp, [])
            return current_tasks != last_tasks
        
        def callback1(data):
            current_tasks = self.tasks.get(camp, [])
            last_tasks = self._last_tasks.get(camp, [])
            
            # 构建 id -> 描述 的映射（id 转为 int）
            before_dict = {int(task[0]): task[1] for task in last_tasks}
            after_dict = {int(task[0]): task[1] for task in current_tasks}
            
            before_ids = set(before_dict.keys())
            after_ids = set(after_dict.keys())
            
            # 计算删除、新增、变化的任务
            deleted_ids = before_ids - after_ids
            added_ids = after_ids - before_ids
            common_ids = before_ids & after_ids
            changed_ids = {tid for tid in common_ids if before_dict[tid] != after_dict[tid]}
            
            # 1. 处理删除的任务：从调度中删除对应的调度项
            if deleted_ids:
                current_schedule = self.schedule.get(camp, [])
                self.schedule[camp] = [
                    item for item in current_schedule 
                    if int(item[0]) not in deleted_ids
                ]
            
            # 2. 组织唤醒字符串（新增和变化的任务）
            parts = []
            if added_ids:
                added_tasks = [(tid, after_dict[tid]) for tid in added_ids]
                parts.append(f"新增的任务：{added_tasks}")
            if changed_ids:
                changed_tasks = [(tid, f"{before_dict[tid]} -> {after_dict[tid]}") for tid in changed_ids]
                parts.append(f"变化的任务：{changed_tasks}")
            
            if parts:
                change_str = "任务发生变化：\n" + "\n".join(parts)
                if "assign_intelligence" in observer._service_wakeup:
                    observer._service_wakeup["assign_intelligence"].append(change_str)
            
            # 更新上一次的任务
            self._last_tasks[camp] = [item for item in current_tasks]
        
        event1 = (trigger1, callback1, "always", None)
        events.append(event1)

        # 事件2：调度指令变化事件
        # 当 self.schedule[camp] 与上一次不同时触发
        def trigger2():
            current_schedule = self.schedule.get(camp, [])
            last_schedule = self._last_schedule.get(camp, [])
            return current_schedule != last_schedule
        
        def callback2(data):
            current_schedule = self.schedule.get(camp, [])
            last_schedule = self._last_schedule.get(camp, [])
            
            # 1. 获取当前阵营的所有队伍
            all_teams = set(self.teams.get(camp, {}).keys())
            
            # 2. 获取被调度的队伍
            scheduled_teams = set()
            for task_id, team_name, extra_info in current_schedule:
                scheduled_teams.add(team_name)
            
            # 3. 解散没有被调度的队伍
            # unscheduled_teams = all_teams - scheduled_teams
            # for team_name in unscheduled_teams:
            #     self.disband_team(camp, team_name)
            
            # 4. 获取当前所有队伍中的 agent
            agents_in_teams = set()
            for team_name in self.teams.get(camp, {}).keys():
                team_members = self.get_team_members(camp, team_name)
                for agent in team_members:
                    agents_in_teams.add(agent.name)
            
            # 5. 清理 self.commands[camp] 中不在队伍中的 agent 的命令
            if camp in self.commands:
                self.commands[camp] = [
                    cmd for cmd in self.commands[camp] 
                    if cmd[0] in agents_in_teams
                ]
            
            # 6. 比较新旧调度，通知有变化的队伍
            # 构建旧调度的 team_name -> (task_id, extra_info) 映射
            old_schedule_map = {}
            for task_id, team_name, extra_info in last_schedule:
                old_schedule_map[team_name] = (task_id, extra_info)
            
            # 遍历新调度
            for task_id, team_name, extra_info in current_schedule:
                if team_name in old_schedule_map:
                    old_task_id, old_extra_info = old_schedule_map[team_name]
                    if task_id == old_task_id and extra_info == old_extra_info:
                        # 完全没有变化，跳过
                        continue

                # 有变化的队伍调度（包含变化或新增），通知队内智能
                task_str = None
                for task in self.tasks.get(camp, []):
                    if task[0] == task_id:
                        task_str = task[1]
                        break
                    
                if not task_str: # 保证任务存在
                    return
                
                change_str = (
                    f"队伍 '{team_name}' 被分配任务：\n"
                    f"任务ID：{task_id}\n"
                    f"任务信息：{task_str}\n"
                    f"附言：{extra_info}"
                )
                service_name = f"team_intelligence:{team_name}"
                if service_name in observer._service_wakeup: # 如果服务存在，说明队伍也存在
                    observer._service_wakeup[service_name].append(change_str)
            
            # 7. 更新上一次的调度
            self._last_schedule[camp] = [item for item in current_schedule]
        
        event2 = (trigger2, callback2, "always", None)
        events.append(event2)

        # 注册所有事件
        for trigger, callback, mode, data in events:
            observer.register_event(trigger=trigger, callback=callback, mode=mode, data=data)

    def assign_intelligence(self, camp:str, service_name:str, wakeup_data: list):
        """
        分配智能：为任务分配队伍
        """
        print(f"\n{'='*70}")
        print(f"🎯 分配智能: 处理阵营 '{camp}'")
        print(f"{'='*70}")
        
        task_list = self.tasks.get(camp, [])
        if not task_list:
            self.schedule[camp] = []
            return
        
        # 生成实体概览（拼入提示词）
        entities_summary = self._generate_entities_summary(camp)
        
        # 生成任务列表文本
        tasks_text = self._generate_tasks_text(task_list)

        # 生成分配历史文本
        assign_history = self._generate_assign_history(camp)
        
        # 创建工具函数
        get_flag_positions = self._make_get_flag_positions()
        get_all_flag_names = self._make_get_all_flag_names()
        get_nearest_entities = self._make_get_nearest_entities(camp)
        get_unassigned_entities = self._make_get_unassigned_entities(camp)
        get_entities_in_radius = self._make_get_entities_in_radius(camp)
        get_team_entities = self._make_get_team_entities(camp)
        create_team = self._make_create_team(camp)
        disband_team = self._make_disband_team(camp)
        
        # 工具函数映射表
        tool_functions = {
            "get_flag_positions": get_flag_positions,
            "get_all_flag_names": get_all_flag_names,
            "get_nearest_entities": get_nearest_entities,
            "get_unassigned_entities": get_unassigned_entities,
            "get_entities_in_radius": get_entities_in_radius,
            "get_team_entities": get_team_entities,
            "create_team": create_team,
            "disband_team": disband_team
        }
        
        # 工具定义
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_all_flag_names",
                    "description": "获取地图上所有旗帜标记的名称列表，用于了解有哪些可用的旗帜名称。",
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
                    "description": "获取指定旗帜的坐标列表。若旗帜不存在会返回空列表。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "旗帜名称（例如“基地1”、“桥1”、“岛1”）"}
                        },
                        "required": ["name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_nearest_entities",
                    "description": "获取距离指定坐标最近的N个实体。返回实体名称列表，按距离从近到远排序。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "x": {"type": "integer", "description": "目标x坐标"},
                            "y": {"type": "integer", "description": "目标y坐标"},
                            "z": {"type": "integer", "description": "目标z坐标"},
                            "count": {"type": "integer", "description": "需要的实体数量"},
                            "entity_type": {"type": "string", "description": "实体类型过滤（如'BomberDrone'、'GunCar'等），不传则不限制"}
                        },
                        "required": ["x", "y", "z", "count"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_unassigned_entities",
                    "description": "获取所有未编队的实体名称列表。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "entity_type": {"type": "string", "description": "实体类型过滤（如'BomberDrone'、'GunCar'等），不传则不限制"}
                        },
                        "required": []
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_entities_in_radius",
                    "description": "获取指定坐标半径范围内的所有实体名称列表。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "x": {"type": "integer", "description": "中心x坐标"},
                            "y": {"type": "integer", "description": "中心y坐标"},
                            "z": {"type": "integer", "description": "中心z坐标"},
                            "radius": {"type": "integer", "description": "搜索半径（曼哈顿距离）"},
                            "entity_type": {"type": "string", "description": "实体类型过滤（如'BomberDrone'、'GunCar'等），不传则不限制"}
                        },
                        "required": ["x", "y", "z", "radius"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_team_entities",
                    "description": "获取指定队伍的所有成员信息，包括名称、类型和按类型统计。",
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
                    "name": "create_team",
                    "description": "创建一个新队伍并添加成员。如果队名已存在会先解散再重建。如果实体已在其他队伍会被重新分配到当前队伍。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "team_name": {"type": "string", "description": "队伍名称"},
                            "entity_names": {"type": "array", "items": {"type": "string"}, "description": "成员实体名称列表"}
                        },
                        "required": ["team_name", "entity_names"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "disband_team",
                    "description": "解散指定队伍，队内成员将变为未编队状态。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "team_name": {"type": "string", "description": "要解散的队伍名称"}
                        },
                        "required": ["team_name"]
                    }
                }
            }
        ]
        
        # 系统提示词
        system_message = """你是一个军事任务分配助手，负责根据当前的任务列表为当前阵营的实体进行队伍重构以及任务划分。

你的职责：
1. 分析每个任务的需求（目标位置、所需兵力、单位类型要求）
2. 使用工具函数查询地图信息和筛选合适的实体
3. 创建队伍并分配成员
4. 输出最终的调度方案

注意事项：
- 每个队伍最多只能被分配一个任务
- 一个任务可以分配给多个队伍，但最好只分配一个队伍
- 优先使用未编队的实体，避免拆散现有队伍（除非必要）
- 根据任务目标位置，优先选择距离较近的实体
- 任务分配需要参考上次分配记录，原则上相同的任务应该交给上次分配的队伍继续执行，除非上次分配的队伍已经不存在
"""

        user_message = f"""
地图说明：
{map_description}

兵种说明：
BomberDrone(3D) - 只能打击地面目标(2D)
ArtilleryCar(2D) - 低射速高射程高伤害，只能击打地面目标(2D)
GunCar(2D) -高射速低射程低伤害，只能击打地面目标(2D)
AntiDroneCar(2D) - 中等属性，可击打地面或空中目标(2D、3D)

{entities_summary}

当前任务列表：
{tasks_text}

任务分配历史：
{assign_history}

你需要分析以上任务与分配历史，合理创建队伍并分配。完成所有队伍创建后，输出调度方案。
无变化或新增的调度，如果需要保留，也应该重新输出一次，你当前输出的调度方案会完全覆盖上次的结果。
分配需要快速且果断。

调度方案格式必须用 # 符号包裹，例如：#(1|team_name_1|info)(2|team_name_2|info)#
一次输出只能包含一组#符号包裹的结构，其中每个元组第一个值是任务id（整数），第二个值是队伍名称，第三个值是可选的额外附言，例如这个队伍只需要完成任务中的一部分，或者有相关的已知坐标信息进行补充。
如果包含坐标，请用中括号包裹，例如[10,30,0],避免小括号影响后续解析。

特别的，极少数情况下，并行判断智能输出的任务会由于实体不足无法并行，此时你应该输出
#parallel_judgment_intelligence:xxx#，来要求并行判断智能输出更少的任务，其中":xxx"是你可以追加的理由，这不是必须的。

你当前被唤醒的原因：
{"\n\n".join(wakeup_data)}
    """
        
        # 调用大模型
        result = chat_stream(
            user_message=user_message,
            system_message=system_message,
            tools=tools,
            tool_functions=tool_functions,
            show_tool_calls=True,
            show_reasoning=False,
            max_iterations=100,
            model=self.model[camp] if hasattr(self, "model") else None
        )
        with open(_log_path(self, data = {"camp":camp, "service_name":service_name}), 'w', encoding = 'utf-8') as f:
            f.write(f"\n{'=' * 24} {datetime.now():%Y-%m-%d %H:%M:%S} {'=' * 24}\n")
            f.write(json.dumps(result, ensure_ascii=False, indent=2))
        
        if not result.get('success'):
            print(f"模型调用失败，递归调用")
            self.assign_intelligence(camp, service_name, wakeup_data)
            return
        
        content = result.get('content', '')
        
        # 解析调度方案
        match = re.search(r'#(.+?)#', content)
        if not match:
            print(f"未能从模型输出中解析到调度方案，递归调用")
            self.assign_intelligence(camp, service_name, wakeup_data)
            return

        schedule_str = match.group(1)

        if schedule_str.startswith("parallel_judgment_intelligence"):
            # 获取观察者
            observer = self._observers.get(camp)
            if observer:
                # 尝试获取冒号后的原报文
                reason = None
                if ":" in schedule_str:
                    parts = schedule_str.split(":", 1)  # 只分割第一个冒号
                    if len(parts) > 1 and parts[1].strip():
                        reason = parts[1].strip()
                
                # 根据是否有原报文构建唤醒字符串
                if reason:
                    wakeup_str = f"分配智能上报任务无法并行，请减少任务输出，原报文：{reason}"
                else:
                    wakeup_str = "分配智能上报任务无法并行，请减少任务输出"
                
                if "parallel_judgment_intelligence" in observer._service_wakeup:
                    observer._service_wakeup["parallel_judgment_intelligence"].append(wakeup_str)


        schedule_matches = re.findall(r'\((\d+)\s*\|\s*([^|)]+)(?:\s*\|\s*([^)]*))?\)', schedule_str)

        if not schedule_matches:
            print(f"未能解析到有效调度，递归调用")
            self.assign_intelligence(camp, service_name, wakeup_data)
            return

        schedule = []
        for match_groups in schedule_matches:
            task_id = int(match_groups[0])
            team_name = match_groups[1].strip()
            extra_info = match_groups[2].strip() if match_groups[2] else ""
            schedule.append((task_id, team_name, extra_info))

        self.schedule[camp] = schedule

    def _generate_entities_summary(self, camp: str) -> str:
        """生成实体概览文本（按类型统计）"""
        camp_entities = self.entities.get(camp, {})
        camp_teams = self.teams.get(camp, {})
        
        if not camp_entities:
            return f"阵营 '{camp}' 无实体资源。"
        
        # 统计数据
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
        
        # 构建文本
        lines = [
            f"═══════════════════════════════════════",
            f"阵营 '{camp}' 实体资源概览",
            f"═══════════════════════════════════════",
            f"总兵力：{total}",
            f"",
            f"按类型统计："
        ]
        
        for type_name, stats in type_stats.items():
            lines.append(f"  - {type_name}: {stats['total']}（已分配{stats['assigned']}）")
        
        lines.append(f"")
        lines.append(f"按编队状态：")
        
        # 已编队队伍信息（按类型统计）
        for team_name, members in camp_teams.items():
            team_type_count = {}
            for m in members:
                m_type = m.type
                team_type_count[m_type] = team_type_count.get(m_type, 0) + 1
            type_str = ", ".join([f"{t}×{c}" for t, c in team_type_count.items()])
            lines.append(f"  • 队伍 {team_name} ({len(members)}人): {type_str}")
        
        # 未编队统计（按类型统计）
        unassigned_type_count = {}
        unassigned_count = 0
        for name, info in camp_entities.items():
            if info['team'] is None:
                agent = info['instance']
                agent_type = agent.type
                unassigned_type_count[agent_type] = unassigned_type_count.get(agent_type, 0) + 1
                unassigned_count += 1
        
        if unassigned_count > 0:
            type_str = ", ".join([f"{t}×{c}" for t, c in unassigned_type_count.items()])
            lines.append(f"  • 【未编队】({unassigned_count}人): {type_str}")
        else:
            lines.append(f"  • 【未编队】(0人)")
        
        lines.append(f"═══════════════════════════════════════")
        
        return "\n".join(lines)

    def _generate_tasks_text(self, task_list: list) -> str:
        """生成任务列表文本"""  
        lines = []
        for task_id, task_str in task_list:
            lines.append(f"  任务ID {task_id}: {task_str}")
        return "\n".join(lines)

    def _generate_assign_history(self, camp: str) -> str:
        """生成分配历史文本"""
        lines = []
        history = self.schedule.get(camp, [])
        if not history:
            return "无"
        for task_id, team_name, extra_info in history:
            lines.append(f"  任务ID: {task_id}, 队伍名称: {team_name}, 额外信息: {extra_info}")
        return "\n".join(lines)

    def _make_get_nearest_entities(self, camp: str):
        """工厂方法：创建获取最近实体的闭包函数"""
        def get_nearest_entities(x: int, y: int, z: int, count: int, entity_type: str = None) -> list:
            """获取距离指定坐标最近的N个实体"""
            target = (x, y, z)
            camp_entities = self.entities.get(camp, {})
            
            candidates = []
            for name, info in camp_entities.items():
                agent = info['instance']
                if entity_type and agent.type != entity_type:
                    continue
                dist = self._manhattan_distance(agent.pos, target)
                candidates.append((name, dist))
            
            candidates.sort(key=lambda x: x[1])
            return [name for name, _ in candidates[:count]]
        
        return get_nearest_entities

    def _make_get_unassigned_entities(self, camp: str):
        """工厂方法：创建获取未编队实体的闭包函数"""
        def get_unassigned_entities(entity_type: str = None) -> list:
            """获取所有未编队的实体"""
            camp_entities = self.entities.get(camp, {})
            
            result = []
            for name, info in camp_entities.items():
                if info['team'] is not None:
                    continue
                agent = info['instance']
                if entity_type and agent.type != entity_type:
                    continue
                result.append(name)
            
            return result
        
        return get_unassigned_entities

    def _make_get_entities_in_radius(self, camp: str):
        """工厂方法：创建获取范围内实体的闭包函数"""
        def get_entities_in_radius(x: int, y: int, z: int, radius: int, entity_type: str = None) -> list:
            """获取指定坐标半径范围内的所有实体"""
            center = (x, y, z)
            camp_entities = self.entities.get(camp, {})
            
            result = []
            for name, info in camp_entities.items():
                agent = info['instance']
                if entity_type and agent.type != entity_type:
                    continue
                dist = self._manhattan_distance(agent.pos, center)
                if dist <= radius:
                    result.append(name)
            
            return result
        
        return get_entities_in_radius

    def _make_get_team_entities(self, camp: str):
        """工厂方法：创建获取队伍成员的闭包函数"""
        def get_team_entities(team_name: str) -> dict:
            """获取指定队伍的所有成员信息"""
            camp_teams = self.teams.get(camp, {})
            
            if team_name not in camp_teams:
                return {"members": [], "by_type": {}}
            
            members = camp_teams[team_name]
            member_list = []
            type_count = {}
            
            for agent in members:
                agent_type = agent.type
                member_list.append({
                    "name": agent.name,
                    "type": agent_type
                })
                type_count[agent_type] = type_count.get(agent_type, 0) + 1
            
            return {
                "members": member_list,
                "by_type": type_count
            }
        
        return get_team_entities

    def _make_create_team(self, camp: str):
        """工厂方法：创建队伍创建的闭包函数"""
        def create_team(team_name: str, entity_names: list) -> str:
            """创建队伍并添加成员"""
            try:
                self.create_team(camp, team_name, *entity_names)
                return f"成功创建队伍 '{team_name}'，成员：{entity_names}"
            except Exception as e:
                return f"创建队伍失败：{str(e)}"
        
        return create_team

    def _make_disband_team(self, camp: str):
        """工厂方法：创建队伍解散的闭包函数"""
        def disband_team(team_name: str) -> str:
            """解散指定队伍"""
            try:
                self.disband_team(camp, team_name)
                return f"成功解散队伍 '{team_name}'"
            except Exception as e:
                return f"解散队伍失败：{str(e)}"
        
        return disband_team

    # ==================== 通用指令更新方法 ====================
    
    def _update_commands_for_agents(self, camp: str, new_commands: list):
        """
        更新指定阵营的指令（通用方法）
        
        Args:
            camp: 阵营名称
            new_commands: 新指令列表 [(agent_name, cmd, param), ...]
        """
        if camp not in self.commands:
            self.commands[camp] = []
        
        # 统计新指令涉及的所有 agent 名字
        new_agent_names = set(cmd[0] for cmd in new_commands)
        
        # 删除这些 agent 的所有旧指令
        self.commands[camp] = [
            cmd for cmd in self.commands[camp] 
            if cmd[0] not in new_agent_names
        ]
        
        # 添加所有新指令
        self.commands[camp].extend(new_commands)

    # ==================== 自动攻击功能 ====================

    def _generate_auto_attack_commands(self, camp: str, team_members: list) -> tuple:
        """
        自动锁敌攻击指令生成
        
        Args:
            camp: 己方阵营
            team_members: 队伍成员列表
        
        Returns:
            tuple: (commands_list, target_agent) 或 ([], None) 如果无目标
        """
        # 1. 过滤有效成员
        active_members = [m for m in team_members if m.is_logged_in]
        if not active_members:
            return [], None
        
        # 2. 计算队伍重心
        center_x = sum(m.pos[0] for m in active_members) / len(active_members)
        center_y = sum(m.pos[1] for m in active_members) / len(active_members)
        center_z = sum(m.pos[2] for m in active_members) / len(active_members)
        center = (center_x, center_y, center_z)
        
        # 3. 收集非己方阵营的所有存活实体
        enemies = []
        for other_camp, entities in self.entities.items():
            if other_camp == camp:
                continue
            for name, info in entities.items():
                agent = info['instance']
                if agent.is_logged_in and agent.health > 0:
                    enemies.append(agent)
        
        if not enemies:
            return [], None
        
        # 4. 找到离重心最近的敌方实体
        target = min(enemies, key=lambda e: self._manhattan_distance(center, e.pos))
        
        # 5. 生成指令
        commands = []
        for member in active_members:
            commands.append((member.name, "approach_to_agent", target.name))
        
        return commands, target

    def _handle_auto_attack(self, camp: str, team_members: list, team_name: str) -> list:
        """
        处理自动攻击模式
        
        Args:
            camp: 阵营名称
            team_members: 队伍成员列表
            team_name: 队伍名称
        
        Returns:
            list: 生成的指令列表
        """
        commands, target = self._generate_auto_attack_commands(camp, team_members)
        
        if not commands or not target:
            print(f"   ⚠️ 队伍 '{team_name}' 无法找到攻击目标")
            return []
        
        print(f"   🎯 队伍 '{team_name}' 锁定目标: {target.name}")
        
        # 注册事件：目标被击杀时重新寻敌
        observer = self._observers.get(camp)
        if observer:
            def make_trigger(target_agent):
                def trigger():
                    return target_agent.health <= 0
                return trigger
            
            def make_callback(commander, cp, members, t_name):
                def callback(data):
                    print(f"   💀 队伍 '{t_name}' 的目标已被击杀，重新寻敌...")
                    
                    # 重新获取当前队伍成员（可能有成员阵亡）
                    try:
                        current_members = commander.get_team_members(cp, t_name)
                    except ValueError:
                        print(f"   ⚠️ 队伍 '{t_name}' 已不存在，停止自动攻击")
                        return
                    
                    if not current_members:
                        print(f"   ⚠️ 队伍 '{t_name}' 无存活成员，停止自动攻击")
                        return
                    
                    # 重新生成指令
                    new_commands, new_target = commander._generate_auto_attack_commands(cp, current_members)
                    
                    if new_commands and new_target:
                        # 更新指令
                        commander._update_commands_for_agents(cp, new_commands)
                        print(f"   🎯 队伍 '{t_name}' 锁定新目标: {new_target.name}")
                        
                        # 递归注册新的监听事件
                        obs = commander._observers.get(cp)
                        if obs:
                            obs.register_event(
                                trigger=make_trigger(new_target),
                                callback=make_callback(commander, cp, current_members, t_name),
                                mode="once",
                                data=None
                            )
                    else:
                        print(f"   ✅ 队伍 '{t_name}' 无更多目标，自动攻击结束")
                
                return callback
            
            observer.register_event(
                trigger=make_trigger(target),
                callback=make_callback(self, camp, team_members, team_name),
                mode="once",
                data=None
            )
        
        return commands

    def team_intelligence(self, camp: str, service_name: str, wakeup_data: list):
        """
        队内智能：为队伍成员生成具体指令
        
        :param camp: 阵营名称
        :param service_name: 服务名称，格式为 "team_intelligence:team_name"
        :param wakeup_data: 唤醒数据列表
        """

        # 1. 从服务名称解析队伍名称
        team_name = service_name[len("team_intelligence:"):]
        print(f"\n{'='*70}")
        print(f"🎯 队内智能: 处理阵营 '{camp}' '{team_name}'")
        print(f"{'='*70}")
        
        # 2. 获取该队伍的调度信息
        schedule = self.schedule.get(camp, [])
        team_schedule = None
        for task_id, scheduled_team, more_info in schedule:
            if scheduled_team == team_name:
                team_schedule = (task_id, scheduled_team, more_info)
                break
        
        if not team_schedule:
            print(f"   ℹ️  队伍 '{team_name}' 无调度信息，跳过")
            return
        
        task_id, _, more_info = team_schedule
        
        # 3. 获取队伍成员
        try:
            team_members = self.get_team_members(camp, team_name)
        except ValueError:
            print(f"   ⚠️  警告: 队伍 '{team_name}' 不存在，跳过")
            return
        
        # 4. 查找任务字符串
        task_str = None
        for task in self.tasks.get(camp, []):
            if task[0] == task_id:
                task_str = task[1]
                break
        
        if not task_str or not team_members:
            return
        
        # 5. 生成指令
        new_commands = self._generate_single_team_commands(
            camp, team_members, task_str, more_info, wakeup_data, team_name
        )
        
        # 6. 使用通用方法更新指令
        self._update_commands_for_agents(camp, new_commands)
    
# ============================================================================
# 说明：
# 本文件包含放回原类中的两个方法（保留了类内 4 空格缩进，可直接整段粘贴）：
#
#   1. _generate_single_team_commands
#      在原方法基础上有两处新增：
#        a) user_message 提示词中补充了 @attack:...@ 指令的格式说明
#           （f-string 内无法写注释，该段位于 auto_attack 说明之后，
#             以 "如果需要集火攻击" 开头）
#        b) 解析逻辑中新增 attack:xxx,xxx 分支（在 static 分支之后，
#           以 "# >>> 新增" / "# <<< 新增" 标注）
#
#   2. _handle_attack_targets（新增方法）
#      指定攻击对象的完整逻辑：
#        - 全员进攻目标列表中第一个仍存在的对象
#        - 目标死亡后自动切换下一个（切换前先做注释1的任务取消检查）
#        - 所有目标均不存在时，向本队伍 service 的唤醒列表发送消息并终结
# ============================================================================

    def _generate_single_team_commands(self, camp: str, team_members: list, task_str: str, more_info: str, wakeup_data: list, team_name: str):
        """
        单队指令生成函数：为单个队伍根据任务生成具体指令
        
        Args:
            camp: 阵营名称
            team_members: 队伍成员列表
            task_str: 任务字符串描述
            more_info: 额外附言
            wakeup_data: 唤醒数据
            team_name: 队伍名称
        """
        # 创建工具函数
        get_flag_positions = self._make_get_flag_positions()
        get_team_info = self._make_get_team_info(team_members)
        get_all_flag_names = self._make_get_all_flag_names()
        
        # 工具函数映射表
        tool_functions = {
            "get_flag_positions": get_flag_positions,
            "get_team_info": get_team_info,
            "get_all_flag_names": get_all_flag_names
        }
        
        # 工具定义（OpenAI格式）
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_all_flag_names",
                    "description": "获取地图上所有旗帜标记的名称列表，用于了解有哪些可用的旗帜名称。",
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
                    "description": "获取指定旗帜的坐标列表。若旗帜不存在会返回空列表。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "旗帜名称（例如“基地1”、“桥1”、“岛1”）"}
                        },
                        "required": ["name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_team_info",
                    "description": "获取当前队伍成员的详细信息，包括每个成员的名称、类型和当前位置坐标。",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            }
        ]
        
        # 系统提示词
        system_message = """你是一个军事任务中的小队队长，能根据用户对于队伍的指令，输出小队的控制指令。"""

        user_message = f"""
地图说明：
{map_description}

兵种说明：
BomberDrone(3D) - 只能打击地面目标(2D)
ArtilleryCar(2D) - 低射速高射程高伤害，只能击打地面目标(2D)
GunCar(2D) - 高射速低射程低伤害，只能击打地面目标(2D)
AntiDroneCar(2D) - 中等属性，可击打地面或空中目标(2D、3D)

你生成的目标点坐标会被用于队伍内各个可移动实体的调度，成员会按照目标点的分布均匀分配。
目标点坐标的z值影响该目标点的分配，2d成员只会被分配z=0的目标点，3d成员只会被分配z>0的点。
通常情况下，你最多为2d目标和3d目标各生成一个目标点，即最多输出两个点坐标。

若任务涉及轨迹规划，你需要根据被唤醒的原因，推理出当前需要去哪个目标点，你不能指定连续的途径点，你只能指定现在所有实体要到达的目标点。
最终输出的点坐标需要用@符号包裹，例如@(1,1,0)@，又例如@(5,5,3)(70,36,0)@
请勿输出一个实体坐标附近的目标点(例如附近巡逻)，这会被判定为无意义的移动！
如果希望实体待在原地不动，应输出@static@
输出需要快速且果断。

如果出现无法输出新目标点的以下情况，你需要向上层智能进行通信：
任务已经完成时，需要向任务管理智能汇报，请输出@task_management_intelligence@，系统会自动上报任务已完成。

如果任务需要进行自动战斗，锁定并攻击最近的敌方单位，请输出@auto_attack@，系统会自动处理。

如果需要集火攻击指定的一个或多个目标，请输出@attack:目标名称@，多个目标用逗号分隔，例如@attack:Red_1,Green_2@。全队会进攻列表中第一个仍存在的目标，该目标被消灭后系统会自动切换到下一个目标，所有目标都不存在后系统会唤醒并通知你。

你一次输出只能包含一组@符号包裹的结构。

你当前的任务：
{task_str}
额外附言：
{more_info}

当前被唤醒的原因：
{'\n\n'.join(wakeup_data)}
"""
        
        # 调用大模型
        self.log_camp = camp
        self.log_name = team_name
        self.log_model = self.model[camp]
        
        result = chat_stream(
            user_message=user_message,
            system_message=system_message,
            tools=tools,
            tool_functions=tool_functions,
            show_tool_calls=True,
            show_reasoning=False,
            max_iterations=100,
            model=self.model[camp] if hasattr(self, "model") else None
        )
        with open(_log_path(self, data = {"camp":camp, "service_name":team_name}), 'w', encoding = 'utf-8') as f:
            f.write(f"\n{'=' * 24} {datetime.now():%Y-%m-%d %H:%M:%S} {'=' * 24}\n")
            f.write(json.dumps(result, ensure_ascii=False, indent=2))
        
        if not result.get('success'):
            print("队内智能调用失败，递归重新调用")
            return self._generate_single_team_commands(camp, team_members, task_str, more_info, wakeup_data, team_name)
        
        content = result.get('content', '')
        
        # 使用正则解析坐标，匹配 @...@ 包裹的内容
        match = re.search(r'@(.+?)@', content)
        if not match:
            print("队内智能输出无法解析，递归重新调用")
            return self._generate_single_team_commands(camp, team_members, task_str, more_info, wakeup_data, team_name)

        coord_str = match.group(1)

        # 处理任务完成上报
        if coord_str == "task_management_intelligence":
            # 获取观察者
            observer = self._observers.get(camp)
            if observer:
                if team_members:
                    # 计算队伍成员当前位置的重心
                    active_members = [m for m in team_members if m.is_logged_in]
                    if active_members:
                        member_center_x = sum(m.pos[0] for m in active_members) / len(active_members)
                        member_center_y = sum(m.pos[1] for m in active_members) / len(active_members)
                        member_center_z = sum(m.pos[2] for m in active_members) / len(active_members)
                        coord_str_msg = f"({int(member_center_x)},{int(member_center_y)},{int(member_center_z)})"
                        
                        # 向任务管理智能发送唤醒内容
                        wakeup_str = f"队伍 '{team_name}' 已移动到{coord_str_msg} 任务已完成：{task_str}"
                        if "task_management_intelligence" in observer._service_wakeup:
                            observer._service_wakeup["task_management_intelligence"].append(wakeup_str)
            
            return []

        # 处理自动攻击
        if coord_str == "auto_attack":
            return self._handle_auto_attack(camp, team_members, team_name)

        if coord_str == "static":
            return []
        
        # >>> 新增：处理指定攻击对象指令 attack:xxx,xxx（兼容中文冒号“：”和中文逗号“，”）
        normalized_cmd = coord_str.strip().replace("：", ":")
        if re.match(r'(?i)^attack\s*:', normalized_cmd):
            target_part = normalized_cmd.split(":", 1)[1]
            target_names = [t.strip() for t in re.split(r'[,，]', target_part) if t.strip()]
            target_names = list(dict.fromkeys(target_names))  # 去重并保持原有顺序
            if not target_names:
                print("队内智能输出无法解析（attack后无有效目标），递归重新调用")
                return self._generate_single_team_commands(camp, team_members, task_str, more_info, wakeup_data, team_name)
            return self._handle_attack_targets(camp, team_members, team_name, target_names, task_str)
        # <<< 新增
        
        # 匹配所有 (x,y,z) 格式的坐标
        coord_matches = re.findall(r'\((\d+),\s*(\d+),\s*(\d+)\)', coord_str)
        
        if not coord_matches:
            print("队内智能输出无法解析，递归重新调用")
            return self._generate_single_team_commands(camp, team_members, task_str, more_info, wakeup_data, team_name)
        
        # 转换为坐标集合
        target_points = set()
        for x, y, z in coord_matches:
            target_points.add((int(x), int(y), int(z)))
        
        # 调用队伍移动函数生成指令
        commands = self.team_move_to_region(team_members, target_points)

        # 注册监听事件：队伍到达目标点附近时触发
        if target_points:
            # 计算目标点重心
            target_center_x = sum(p[0] for p in target_points) / len(target_points)
            target_center_y = sum(p[1] for p in target_points) / len(target_points)
            target_center_z = sum(p[2] for p in target_points) / len(target_points)
            
            # 获取观察者和服务名称
            observer = self._observers.get(camp)
            if observer:
                service_name = f"team_intelligence:{team_name}"
                
                # 创建 trigger 函数
                def make_trigger(members, tx, ty, tz):
                    def trigger():
                        active_members = [m for m in members if m.is_logged_in]
                        if not active_members:
                            return False
                        # 计算队伍成员当前位置的重心
                        member_center_x = sum(m.pos[0] for m in active_members) / len(active_members)
                        member_center_y = sum(m.pos[1] for m in active_members) / len(active_members)
                        member_center_z = sum(m.pos[2] for m in active_members) / len(active_members)
                        # 计算曼哈顿距离
                        distance = (
                            abs(member_center_x - tx) + 
                            abs(member_center_y - ty) + 
                            abs(member_center_z - tz)
                        )
                        return distance <= 5
                    return trigger
                
                if make_trigger(team_members, target_center_x, target_center_y, target_center_z)():
                    data = {"valid":False}
                else:
                    data = {"valid":True}
                
                # 创建 callback 函数
                def make_callback(obs, svc_name, tx, ty, tz):
                    def callback(data):
                        coord_str = f"({int(tx)},{int(ty)},{int(tz)})"
                        if self._observers[camp].block:
                            wakeup_str = f"成员已移动到{coord_str}"
                        else:
                            if data['valid']:
                                wakeup_str = f"成员已移动到{coord_str}"
                            else:
                                wakeup_str = f"[系统]当前目标点{target_points}距离过近，如需驻守此地，请输出@static@"
                        if svc_name in obs._service_wakeup:
                            obs._service_wakeup[svc_name].append(wakeup_str)
                    return callback
                
                # 注册事件
                observer.register_event(
                    trigger=make_trigger(team_members, target_center_x, target_center_y, target_center_z),
                    callback=make_callback(observer, service_name, target_center_x, target_center_y, target_center_z),
                    mode="once",
                    data=data
                )
        
        return commands

    def _handle_attack_targets(self, camp: str, team_members: list, team_name: str, target_names: list, task_str: str):
        """
        处理指定攻击对象指令（attack:xxx,xxx...）

        全队进攻 target_names 中第一个仍然存在的目标；
        目标死亡后（从 self.controller.agents 中消失），经过注释1检查后，
        自动切换到下一个仍存在的目标并重新注册监听（递归），
        直到所有目标均不存在（递归终结并向本队伍 service 唤醒列表发消息），
        或任务已被取消（静默终止，不再生成新指令）。

        Args:
            camp: 阵营名称
            team_members: 队伍成员列表
            team_name: 队伍名称
            target_names: 攻击目标名称列表（已去重，保持指令中的顺序）
            task_str: 首次运行 _generate_single_team_commands 时的任务字符串，
                      用于注释1的任务取消检查
        """
        observer = self._observers.get(camp)
        service_name = f"team_intelligence:{team_name}"

        def find_alive_target():
            """按指令顺序返回第一个仍存在于 controller.agents 中的目标，全部不存在则返回 None"""
            for name in target_names:
                if name in self.controller.agents:
                    return name
            return None

        def task_still_exists():
            """注释1：检查首次运行时的 task_str 是否仍在本阵营任务列表中，不在则说明任务已被取消"""
            return any(t_str == task_str for _, t_str in self.tasks.get(camp, []))

        def notify(msg):
            """向本队伍 service 的唤醒列表发送消息"""
            if observer and service_name in observer._service_wakeup:
                observer._service_wakeup[service_name].append(msg)

        def make_commands(target_name):
            """为队内每个成员生成进攻指定对象的指令"""
            return [(member.name, "approach_to_agent", target_name) for member in team_members]

        def register_target_death_event(target_name):
            """注册监听：当前目标死亡（从 controller.agents 中消失）时，自动切换到下一个目标"""
            if not observer:
                return

            def trigger():
                return target_name not in self.controller.agents

            def callback(data):
                # 注释1：生成下一批指令前，必须先检查任务是否仍然存在
                if not task_still_exists():
                    # 任务已被取消，终止后续所有新指令（静默终止，不发唤醒）
                    return

                next_target = find_alive_target()
                if next_target is None:
                    # 没有新的合法目标，递归终结，向唤醒列表发送消息
                    notify(f"[系统]攻击目标（{'、'.join(target_names)}）已全部被消灭或不存在，指定攻击已结束，请决策下一步行动")
                    return

                # 实时生成下一批指令并下发（自动覆盖旧指令，无需考虑我方成员存活情况）
                self._update_commands_for_agents(camp, make_commands(next_target))
                # 递归：继续监听新目标的死亡
                register_target_death_event(next_target)

            observer.register_event(
                trigger=trigger,
                callback=callback,
                mode="once",
                data={"valid": True}  # 占位，保持与既有事件注册格式一致，本回调不读取
            )

        # ---- 首次解析执行 ----
        first_target = find_alive_target()
        if first_target is None:
            # 所有目标均不存在：上报情况并返回空指令，下一帧本队智能会被重新唤醒调用
            notify(f"[系统]指定的攻击目标（{'、'.join(target_names)}）均不存在（可能从未存在或已被消灭），请重新决策")
            return []

        register_target_death_event(first_target)
        return make_commands(first_target)

    def _make_get_flag_positions(self):
        """工厂方法：创建获取旗帜坐标的闭包函数"""
        def get_flag_positions(name: str) -> list:
            """
            获取指定旗帜的坐标列表
            
            Args:
                name: 旗帜名称（无需添加flag_前缀）
            
            Returns:
                该旗帜所有标记位置的坐标列表
            """
            flag_name = f"flag_{name}"
            
            return self.controller.world.staticground.get_region_positions(flag_name)
        
        return get_flag_positions
    
    def _make_get_all_flag_names(self):
        """工厂方法：创建获取所有旗帜名称的闭包函数"""
        def get_all_flag_names() -> list:
            """
            获取地图上所有旗帜标记的名称列表
            
            Returns:
                所有旗帜名称的列表（不含flag_前缀）
            """
            region_markers = self.controller.world.staticground.region_markers
            flag_names = []
            for key in region_markers.keys():
                if key.startswith("flag_"):
                    flag_names.append(key[5:])  # 去掉 "flag_" 前缀
            return flag_names
    
        return get_all_flag_names

    def _make_get_team_info(self, team_members: list):
        """工厂方法：创建获取队伍成员信息的闭包函数"""
        def get_team_info() -> dict:
            """
            获取队伍成员的详细信息
            
            Returns:
                包含所有队员信息的字典，key为成员名称
            """
            info = {}
            active_members = [m for m in team_members if m.is_logged_in]
            for agent in active_members:
                info[agent.name] = {
                    "type": agent.type,
                    "pos": agent.pos
                }
            return info
        
        return get_team_info
    
    
    # ==================== 队伍移动方法 (完整版) ====================
    
    def team_move_to_region(self, team_members: list, target_points: set) -> list:
        """
        队伍移动方法：区域优化版（含死区处理）
        
        逻辑流程：
        1. 按照 mode 分组 (2D/3D)。
        2. 对每组：
           a. 筛选有效目标点。
           b. 若无有效点 -> BFS 搜寻最近的一个空点作为锚点。
           c. 若点数 < 人数 -> BFS 扩展补足点数。
           d. 分配并生成指令。
        """
        if not team_members or not target_points:
            return []
        
        # 1. 分类成员
        members_2d = [m for m in team_members if m.mode == '2d']
        members_3d = [m for m in team_members if m.mode == '3d']
        
        # 2. 分类目标点
        targets_2d = {p for p in target_points if p[2] == 0}
        targets_3d = {p for p in target_points if p[2] != 0}
        commands = []
        
        # 3. 处理 2D 组
        if members_2d:
            world = members_2d[0].world
            cmds = self._process_group_targets(members_2d, targets_2d, world, mode='2d')
            commands.extend(cmds)
        
        # 4. 处理 3D 组
        if members_3d:
            world = members_3d[0].world
            cmds = self._process_group_targets(members_3d, targets_3d, world, mode='3d')
            commands.extend(cmds)
            
        return commands

    def _process_group_targets(self, members: list, raw_targets: set, world, mode: str) -> list:
        """
        处理单组移动逻辑 (集成冗余策略)
        """
        if not members:
            return []
        
        active_members = [m for m in members if m.is_logged_in]
        if not active_members:
            return []


        # 获取本队成员位置集合
        member_positions = {m.pos for m in active_members}
        member_count = len(active_members)
        
        # === 冗余策略核心 ===
        # 计算需要的总坑位数：人数 + 冗余量
        # 策略：至少预留 2 个额外空位，或总人数的 20% (取较大者)
        # 这确保了即使部分点因为动态原因(如卡位)变得不理想，贪心算法也有备选的优质空位可供选择
        redundancy = max(2, int(member_count * 0.2))
        total_slots_needed = member_count + redundancy
        
        # --- 步骤 1: 筛选初始有效点 ---
        valid_targets = []
        for p in raw_targets:
            # 有效条件：点完全空，或者点虽被占用但是被本队成员占用
            if world.is_empty(p, mode=mode):
                valid_targets.append(p)
            elif world.staticground.is_static_empty(p, mode=mode) and p in member_positions:
                valid_targets.append(p)
        
        # --- 步骤 2: 死区处理 (锚点搜寻) ---
        # 如果原始目标全废了 (全是墙或全是敌人)，必须找一个落脚点
        if not valid_targets and raw_targets:
            print(f"   ⚠️ 目标区域完全不可用，正在搜寻最近的锚点...")
            anchor = self._find_nearest_valid_point(world, raw_targets, mode)
            if anchor:
                valid_targets.append(anchor)
                print(f"   ✅ 找到锚点: {anchor}")
            else:
                print(f"   ❌ 致命错误: 无法找到任何可通行的锚点，放弃移动。")
                return []

        # --- 步骤 3: 数量补足 (BFS 扩展 + 冗余) ---
        final_targets = list(valid_targets)
        
        # 扩展直到满足 total_slots_needed (含冗余)
        if len(final_targets) < total_slots_needed:
            final_targets = self._expand_targets_bfs(world, final_targets, total_slots_needed, mode)
        
        print(f"   📊 冗余计算: 成员 {member_count} 人 -> 准备 {len(final_targets)} 个目标点 (含冗余)")

        # --- 步骤 4: 分配与生成 ---
        # 即使 targets 多于 members，分配函数也会在所有 members 分配完后停止
        # 此时 members 会从更大的 final_targets 池中抢占距离自己最近的最优位置
        assignments = self._assign_targets_to_members(active_members, final_targets)
        
        commands = []
        for agent, target in assignments:
            if agent.pos == target:
                continue # 已到位
            
            param = f"{target[0]},{target[1]},{target[2]}"
            commands.append((agent.name, "approach_to", param))
            
        return commands
    
    def _find_nearest_valid_point(self, world, blocked_targets: set, mode: str):
        """
        当所有目标点都被阻挡时，从被阻挡的点集出发，向外 BFS 找到第一个完全空的点。
        """
        queue = deque(list(blocked_targets))
        visited = set(blocked_targets)
        dims = world.staticground.dims
        
        # 确定搜索方向
        if mode == '2d':
            offsets = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]
        else:
            offsets = [(1,0,0), (-1,0,0), (0,1,0), (0,-1,0), (0,0,1), (0,0,-1)]

        while queue:
            current = queue.popleft()
            
            cx, cy, cz = current
            for dx, dy, dz in offsets:
                nx, ny, nz = cx + dx, cy + dy, cz + dz
                neighbor = (nx, ny, nz)
                
                # 边界检查
                if not (0 <= nx < dims[0] and 0 <= ny < dims[1] and 0 <= nz < dims[2]):
                    continue
                
                if neighbor in visited:
                    continue
                visited.add(neighbor)
                
                # 找到第一个完全空的点，立即返回
                if world.is_empty(neighbor, mode=mode):
                    return neighbor
                
                # 如果不是空的，把它加入队列继续往外找 (因为它可能是一个动态障碍物，我们要绕过它找空地)
                queue.append(neighbor)
        
        return None

    def _expand_targets_bfs(self, world, seed_targets: list, count_needed: int, mode: str) -> list:
        """
        BFS 扩展算法：以种子点为中心，寻找最近的空闲点
        """
        print(f"   🔄 正在扩展阵型 (当前{len(seed_targets)} -> 目标{count_needed})...")
        
        results = list(seed_targets)
        visited = set(seed_targets)
        queue = deque(seed_targets)
        dims = world.staticground.dims
        
        if mode == '2d':
            offsets = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]
        else:
            offsets = [(1,0,0), (-1,0,0), (0,1,0), (0,-1,0), (0,0,1), (0,0,-1)]

        while len(results) < count_needed and queue:
            current = queue.popleft()
            
            cx, cy, cz = current
            for dx, dy, dz in offsets:
                nx, ny, nz = cx + dx, cy + dy, cz + dz
                neighbor = (nx, ny, nz)
                
                if not (0 <= nx < dims[0] and 0 <= ny < dims[1] and 0 <= nz < dims[2]):
                    continue
                
                if neighbor in visited:
                    continue
                visited.add(neighbor)
                
                # 只有完全空的点才能作为新目标
                if world.is_empty(neighbor, mode=mode):
                    results.append(neighbor)
                    queue.append(neighbor)
                    
                    if len(results) >= count_needed:
                        break
                        
        return results

    def _assign_targets_to_members(self, members: list, targets: list) -> list:
        """
        将目标点分配给成员 (贪心策略)
        """
        assignments = []
        remaining_members = members.copy()
        remaining_targets = list(targets)
        
        # 1. 优先保留已就位的
        for member in members[:]:
            if member.pos in remaining_targets:
                assignments.append((member, member.pos))
                if member in remaining_members: remaining_members.remove(member)
                if member.pos in remaining_targets: remaining_targets.remove(member.pos)
        
        # 2. 分配剩余的 (寻找全局最近对)
        while remaining_members and remaining_targets:
            best_pair = None
            min_dist = float('inf')
            best_m_idx = -1
            best_t_idx = -1
            
            for m_i, member in enumerate(remaining_members):
                for t_i, target in enumerate(remaining_targets):
                    dist = self._manhattan_distance(member.pos, target)
                    if dist < min_dist:
                        min_dist = dist
                        best_pair = (member, target)
                        best_m_idx = m_i
                        best_t_idx = t_i
            
            if best_pair:
                assignments.append(best_pair)
                remaining_members.pop(best_m_idx)
                remaining_targets.pop(best_t_idx)
            else:
                break
                
        return assignments

    @staticmethod
    def _manhattan_distance(a: tuple, b: tuple) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])

    def get_nearest_enemy_targets(self) -> list[tuple[str, str, str]]:
        """
        对于每个实体，找到离它最近的非同阵营实体（基于曼哈顿距离）。
        
        Returns:
            list[tuple[str, str, str]]: 形如 [(entity_name, "attack", nearest_enemy_name), ...] 的列表
        """
        result: list[tuple[str, str, str]] = []
        
        # 先收集所有实体的信息：(实体名, 位置, 阵营)
        all_entities: list[tuple[str, tuple[int, int, int], str]] = []
        for camp, entities in self.entities.items():
            for entity_name, entity_info in entities.items():
                pos = entity_info['instance'].pos
                all_entities.append((entity_name, pos, camp))
        
        # 对于每个实体，找到最近的非同阵营实体
        for entity_name, pos, camp in all_entities:
            min_distance = float('inf')
            nearest_enemy: Optional[str] = None
            
            for other_name, other_pos, other_camp in all_entities:
                # 跳过同阵营的实体
                if other_camp == camp:
                    continue
                
                # 计算曼哈顿距离 (三维)
                distance = (
                    abs(pos[0] - other_pos[0]) + 
                    abs(pos[1] - other_pos[1]) + 
                    abs(pos[2] - other_pos[2])
                )
                
                if distance < min_distance:
                    min_distance = distance
                    nearest_enemy = other_name
            
            # 如果存在敌方实体，添加到结果列表
            if nearest_enemy is not None:
                result.append((entity_name, "attack", nearest_enemy))
                #result.append((entity_name, "approach_to_agent", nearest_enemy)) # 演示
        
        return result
    
    def submit_tasks(self) -> dict:
        """
        递交任务：将所有阵营的指令提交给执行层执行
        
        :return: 控制器执行后的结果字典
        """
        
        # 1. 合并所有阵营的指令
        all_commands = []
        for camp, commands in self.commands.items():
            all_commands.extend(commands)

        all_commands.extend(self.get_nearest_enemy_targets())
        
        # 2. 提交给控制器执行
        result = self.controller.execute_frame(all_commands)
        dead_list = result.get("dead_list", [])
        for agent_name in dead_list:
            self.logout(agent_name)
        
        # 3. 队内智能服务更新
        self._update_team_intelligence_services()
        
        # 4. 通知所有观察者
        for observer in self._observers.values():
            observer.on_frame_executed()
        
        return result