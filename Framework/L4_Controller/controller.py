"""
L4 Controller - 系统控制器

负责：
1. Agent 实例生命周期管理
2. 指令编译（高级指令 -> 底层移动指令）
3. 时间管理（时间帧、速度控制）
4. 世界更新（执行移动指令）
"""
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from Framework.L2_PhysicalConstraints.physicalconstraints import PhysicalConstraints
from Framework.L3_Agent.agent import Agent
from Framework.L4_Controller import utils as command_utils
import os
import hashlib


class Controller:
    """
    系统控制器 - 世界最高层管理类，算法最底层控制类
    """
    


    def __init__(self, ground_data=None, region_markers: dict = None, map_path: str = None,
                num_threads: int = None):
        """
        初始化控制器
        
        :param ground_data: 三维地图数据（与 map_path 二选一）
        :param region_markers: 可选的区域标记字典 {'区域名': 区域数据}
        :param map_path: 地图文件路径（与 ground_data 二选一）
        :param num_threads: 寻路并行线程数，默认 4
        """
        
        # 参数验证
        if map_path is not None and ground_data is not None:
            raise ValueError("map_path 和 ground_data 不能同时指定")
        if map_path is None and ground_data is None:
            raise ValueError("必须指定 map_path 或 ground_data 其中之一")
        
        # 从文件加载地图
        if map_path is not None:
            ground_data, region_markers = self._load_map(map_path)
        
        # 初始化物理约束层
        self.world = PhysicalConstraints(ground_data)

        # 区域标记变更版本号（供代价地图缓存失效检测）
        self._region_version = 0
        
        # 添加区域标记
        if region_markers:
            for name, data in region_markers.items():
                self.add_region_marker(name, data)
        
        # 维护所有 agent 实例：{name: Agent}
        self.agents: dict[str, Agent] = {}
        
        # 时间帧计数器
        self.current_frame = 0

        # 线程池（常驻，避免每帧创建/销毁开销）
        if num_threads is None:
            num_threads = os.cpu_count() or 4
        self._num_threads = num_threads
        self._thread_pool = ThreadPoolExecutor(max_workers=num_threads)

        # 寻路缓存（实例级，避免跨实验污染）
        self._cost_map_cache = {}
        self._cost_map_cache_version = -1
        self._passable_2d_cache = {}
        self._cost_map_2d_cache = {}
        self._cache_frame = -1

    # ---- 丢包模式设置 ----

    def set_packet_loss_mode(self, mode: str, probability: float = 0.5, 
                             seed: int = None, agents=None) -> list[str]:
        """
        设置 Agent 的丢包模式。通过 agents 参数灵活选择目标 Agent。

        :param mode: 丢包模式 ('full', 'deadlock', 'random')
        :param probability: 丢包概率，范围 [0.0, 1.0]，默认 0.5
        :param seed: 丢包随机种子，None 为不确定，整数为可复现。
                     每个 Agent 会获得由全局 seed 和自身名称联合派生的独立种子。
        :param agents: 目标选择，支持以下形式：
            - None          → 所有 Agent
            - str           → 单个名称精确匹配，或以 '*' 结尾表示前缀匹配
            - list[str]     → 名称列表，其中每个元素同样支持 '*' 后缀
            - Agent         → 单个 Agent 实例
            - list[Agent]   → Agent 实例列表
            - callable      → 自定义过滤函数 (Agent) -> bool
        :return: 实际被设置的 Agent 名称列表
        """
        targets = self._resolve_agents(agents)
        affected = []
        for agent in targets:
            agent_seed = None if seed is None else int(hashlib.sha256(f"{seed}_{agent.name}".encode()).hexdigest(), 16) & 0x7FFFFFFF
            agent.set_packet_loss_mode(mode, probability, agent_seed)
            affected.append(agent.name)
        return affected

    def _resolve_agents(self, selector) -> list[Agent]:
        """
        将多种选择器形式统一解析为 Agent 实例列表。

        :param selector: 见 set_packet_loss_mode 的 agents 参数说明。
        :return: 匹配到的 Agent 列表。
        :raises ValueError: 精确名称不存在时抛出。
        """
        # None → 全部
        if selector is None:
            return list(self.agents.values())

        # 单个 Agent 实例
        if isinstance(selector, Agent):
            return [selector]

        # callable → 过滤
        if callable(selector):
            return [a for a in self.agents.values() if selector(a)]

        # 单个字符串 → 包装成列表统一处理
        if isinstance(selector, str):
            selector = [selector]

        # 字符串列表（支持 '*' 后缀通配）
        if isinstance(selector, (list, tuple)):
            result = []
            seen = set()
            for item in selector:
                if isinstance(item, Agent):
                    if item.name not in seen:
                        result.append(item)
                        seen.add(item.name)
                elif isinstance(item, str):
                    if item.endswith('*'):
                        prefix = item[:-1]
                        for name, agent in self.agents.items():
                            if name.startswith(prefix) and name not in seen:
                                result.append(agent)
                                seen.add(name)
                    else:
                        if item not in self.agents:
                            raise ValueError(f"Agent '{item}' 不存在")
                        if item not in seen:
                            result.append(self.agents[item])
                            seen.add(item)
                else:
                    raise TypeError(f"不支持的选择器元素类型: {type(item)}")
            return result

        raise TypeError(f"不支持的选择器类型: {type(selector)}")


    def _load_map(self, map_path: str) -> tuple:
        """
        从文件加载地图数据
        
        :param map_path: 地图文件路径
        :return: (ground_data, region_markers)
        """
        
        data = np.load(map_path, allow_pickle=True)
        ground_data = data['ground_data']
        
        # 加载区域标记
        region_markers = None
        if 'region_keys' in data:
            region_keys = data['region_keys']
            region_markers = {}
            for key in region_keys:
                region_markers[key] = data[f'region_{key}']
        
        return ground_data, region_markers

    def save_map(self, save_path: str):
        """
        保存地图数据到文件
        
        :param save_path: 保存路径
        """
        import numpy as np
        
        # 准备保存数据
        save_dict = {
            'ground_data': self.world.staticground.ground
        }
        
        # 保存区域标记
        region_markers = self.world.staticground.region_markers
        if region_markers:
            save_dict['region_keys'] = list(region_markers.keys())
            for key, value in region_markers.items():
                save_dict[f'region_{key}'] = value
        
        np.savez_compressed(save_path, **save_dict)
    
    # ==================== Agent 生命周期管理 ====================
    
    def login_agent(self, name: str, position: tuple, mode: str = '3d', camp: str = None,
                    health: int = 3, attack_power: int = 1, instance = Agent) -> Agent:
        """
        登录一个新的 agent
        
        :param name: agent 唯一名称
        :param position: 初始位置 (x, y, z)
        :param mode: 移动模式 '2d' 或 '3d'
        :param health: 生命值，默认为 3
        :param attack_power: 攻击力，默认为 1
        :return: 创建的 Agent 实例
        :raises ValueError: 如果 agent 名称已存在
        """
        if name in self.agents:
            raise ValueError(f"Agent '{name}' 已存在，无法重复登录")
        
        try:
            agent = instance(world=self.world, name=name, initial_pos=position, mode=mode, camp=camp, health=health, attack_power=attack_power, controller = self)
            self.agents[name] = agent
            return agent
        except Exception as e:
            print(f"❌ Controller: Agent '{name}' 登录失败 - {e}")
            raise
    
    def logout_agent(self, name: str):
        """
        登出一个 agent
        
        :param name: 要登出的 agent 名称
        :raises ValueError: 如果 agent 不存在
        """
        if name not in self.agents:
            raise ValueError(f"Agent '{name}' 不存在，无法登出")
        
        try:
            self.agents[name].logout()
            del self.agents[name]
        except Exception as e:
            print(f"❌ Controller: Agent '{name}' 登出失败 - {e}")
            raise
    
    def get_agent(self, name: str) -> Agent:
        """获取 agent 实例"""
        return self.agents.get(name)
    
    def get_agent_positions(self) -> dict:
        """获取所有 agent 的当前位置"""
        return {name: agent.pos for name, agent in self.agents.items() if agent.is_logged_in}
    
    # ==================== 区域标记管理（封装底层接口） ====================

    def add_region_marker(self, name: str, data):
        """
        添加或更新一个区域标记（通过 Controller 操作以维护缓存一致性）。
        
        :param name: 区域标记名称
        :param data: 与地图同形状的数据
        """
        self.world.staticground.add_region_marker(name, data)
        self._region_version += 1

    def remove_region_marker(self, name: str):
        """
        删除一个区域标记（通过 Controller 操作以维护缓存一致性）。
        
        :param name: 区域标记名称
        """
        self.world.staticground.remove_region_marker(name)
        self._region_version += 1
    
    # ==================== 核心功能 1: 指令编译 ====================
    
    def compile_instructions(self, tasks: list) -> list:
        """
        指令编译：将高级任务翻译为底层指令（多线程并行寻路）
        
        :param tasks: 任务列表，格式为 [(agent_name, command, param), ...]
        :return: 编译后的指令列表 [(agent, "move", delta), ...] 或 [(agent1, "attack", agent2), ...]
        """
        attack_instructions = []
        move_tasks = []  # 需要寻路的任务

        for task in tasks:
            if len(task) != 3:
                print(f"⚠️  警告: 任务格式错误，跳过: {task}")
                continue
            
            agent_name, command, param = task
            
            if agent_name not in self.agents:
                print(f"⚠️  警告: Agent '{agent_name}' 不存在，跳过指令")
                continue
            
            agent = self.agents[agent_name]
            
            # 攻击指令直接处理，不需要寻路
            if command == "attack":
                target_agent = self.agents.get(param)
                if target_agent:
                    attack_instructions.append((agent, "attack", target_agent))
                else:
                    print(f"⚠️  警告: 攻击目标 Agent '{param}' 不存在")
                continue
            
            # 移动类指令收集起来，后续并行处理
            move_tasks.append((agent, command, param))
        

        # ---- 并行执行寻路 ----
        move_instructions = []

        if move_tasks:
            futures = []
            for agent, command, param in move_tasks:
                future = self._thread_pool.submit(self._execute_command, agent, command, param)
                futures.append((agent, future))

            for agent, future in futures:
                try:
                    result = future.result()
                    if result is not None:
                        delta, _ = result
                        if delta != (0, 0, 0):
                            move_instructions.append((agent, "move", delta))
                except Exception as e:
                    print(f"❌ 执行指令失败 - Agent '{agent.name}': {e}")
        
        # 对移动指令按 agent 去重（同一个 agent 只保留最后一条移动指令）
        unique_move_instructions = {}
        for agent, cmd_type, delta in move_instructions:
            unique_move_instructions[agent.name] = (agent, cmd_type, delta)
        
        deduplicated_move = list(unique_move_instructions.values())
        
        if len(deduplicated_move) < len(move_instructions):
            print(f"   ⚠️  移动指令去重：{len(move_instructions)} → {len(deduplicated_move)} 条指令")
        
        return attack_instructions + deduplicated_move
    
    def _execute_command(self, agent: Agent, command: str, param: str):
        """
        执行单个指令，返回 (delta, path_length) 或 None
        """
        if command == "move":
            # 直接移动
            delta = self._parse_delta(param)
            return (delta, 0) if delta != (0, 0, 0) else None
        
        elif command == "pathfind_to":
            # 寻路到坐标
            target_pos = self._parse_position(param)
            return command_utils.pathfind_to(agent, target_pos)
        
        elif command == "pathfind_away":
            # 寻路远离坐标
            target_pos = self._parse_position(param)
            return command_utils.pathfind_away(agent, target_pos)
        
        elif command == "pathfind_to_agent":
            # 寻路到 agent
            target_agent = self.agents.get(param)
            if target_agent:
                return command_utils.pathfind_to_agent(agent, target_agent)
            else:
                print(f"⚠️  警告: 目标 Agent '{param}' 不存在")
                return None
        
        elif command == "pathfind_away_agent":
            # 寻路远离 agent
            target_agent = self.agents.get(param)
            if target_agent:
                return command_utils.pathfind_away_agent(agent, target_agent)
            else:
                print(f"⚠️  警告: 目标 Agent '{param}' 不存在")
                return None
        
        elif command == "approach_to":
            # 靠近坐标
            target_pos = self._parse_position(param)
            return command_utils.approach_to(agent, target_pos)
        
        elif command == "approach_to_agent":
            # 靠近 agent
            target_agent = self.agents.get(param)
            if target_agent:
                return command_utils.approach_to_agent(agent, target_agent)
            else:
                print(f"⚠️  警告: 目标 Agent '{param}' 不存在")
                return None
        
        else:
            print(f"⚠️  警告: 未知指令 '{command}'")
            return None
    
    # ==================== 核心功能 1: 时间管理 ====================
    
    def time_management(self, tasks: list) -> list:
        move_commands = {"move", "pathfind_to", "pathfind_away",
                        "pathfind_to_agent", "pathfind_away_agent",
                        "approach_to", "approach_to_agent"}
        
        valid_tasks = []
        for task in tasks:
            if len(task) != 3:
                valid_tasks.append(task)
                continue
            agent_name, command, param = task
            if command in move_commands:
                agent = self.agents.get(agent_name)
                if agent is not None:
                    behavior = agent.get_current_behavior()
                    if 'speed_decay' in behavior:
                        if self.current_frame % behavior['speed_decay'] != 0:
                            continue
            valid_tasks.append(task)
        
        return valid_tasks
    
    # ==================== 核心功能 3: 世界更新 ====================
    
    def world_update(self, valid_instructions: list) -> tuple[list, list]:
        """
        世界更新：执行所有有效的指令（先攻击后移动）
        
        :param valid_instructions: 有效的指令列表
        :return: (执行结果列表 [(agent_name, success, message), ...], 死亡名单 [agent_name, ...])
        """
        results = []
        dead_set = set()  # 使用 set 去重
        
        # 分离攻击指令和移动指令
        attack_instructions = []
        move_instructions = []
        
        for instruction in valid_instructions:
            agent, cmd_type, param = instruction
            if cmd_type == "attack":
                attack_instructions.append(instruction)
            else:
                move_instructions.append(instruction)
        
        for agent, cmd_type, target in attack_instructions:
            try:
                success, remaining_health, target_name = agent.attack(target)

                # 兼容AOE列表返回
                if isinstance(target_name, list):
                    for tn, rh in zip(target_name, remaining_health):
                        results.append((tn, success, rh))
                        if rh == 0:
                            dead_set.add(tn)
                else:
                    results.append((target_name, success, remaining_health))
                    if remaining_health == 0:
                        dead_set.add(target_name)
            except Exception as e:
                print(f"❌ 执行攻击失败 - Agent '{agent.name}': {e}")
                results.append((agent.name, False, f"异常: {e}"))
                
        # 再执行移动指令
        for agent, cmd_type, delta in move_instructions:
            try:
                success, message = agent.move(delta)
                results.append((agent.name, success, message))
            except Exception as e:
                print(f"❌ 执行移动失败 - Agent '{agent.name}': {e}")
                results.append((agent.name, False, f"异常: {e}"))
        
        return results, list(dead_set)
    
    def _build_frame_snapshots(self):
        sg = self.world.staticground
        dynamic = self.world.dynamic_ground
        
        self._frame_passable_maps = {}
        self._frame_passable_maps_u8 = {}  # 新增：uint8 缓存
        for mode_key in (None, '2d', '3d'):
            p = sg._passable_maps[mode_key] & ~dynamic
            self._frame_passable_maps[mode_key] = p
            self._frame_passable_maps_u8[mode_key] = p.view(np.uint8) if p.dtype == np.bool_ else p.astype(np.uint8)

    # ==================== 主执行函数 ====================
    
    def execute_frame(self, tasks: list) -> dict:
        self._build_frame_snapshots()

        # 阶段 1: 时间管理（过滤本帧不可移动的任务）
        valid_tasks = self.time_management(tasks)

        # 阶段 2: 指令编译（多线程并行寻路）
        compiled_instructions = self.compile_instructions(valid_tasks)

        # 阶段 3: 世界更新
        results, dead_list = self.world_update(compiled_instructions)

        success_count = sum(1 for _, success, _ in results if success)
        failure_count = len(results) - success_count
        if dead_list:
            print(f"   💀 死亡名单：{dead_list}")

        self.current_frame += 1

        return {
            'frame': self.current_frame - 1,
            'total_tasks': len(tasks),
            'compiled': len(compiled_instructions),
            'executed': len(results),
            'success': success_count,
            'failure': failure_count,
            'results': results,
            'dead_list': dead_list,
            'agent_positions': self.get_agent_positions()
        }
    # ==================== 辅助方法 ====================
    
    def _parse_delta(self, param_str: str) -> tuple:
        """解析 delta 字符串，例如 "1,0,0" -> (1, 0, 0)"""
        try:
            parts = param_str.split(',')
            if len(parts) != 3:
                raise ValueError(f"delta 应该包含 3 个分量")
            return (int(parts[0]), int(parts[1]), int(parts[2]))
        except Exception as e:
            print(f"⚠️  警告: 无法解析 delta '{param_str}': {e}")
            return (0, 0, 0)
    
    def _parse_position(self, param_str: str) -> tuple:
        """解析位置字符串，例如 "50,50,0" -> (50, 50, 0)"""
        try:
            parts = param_str.split(',')
            if len(parts) != 3:
                raise ValueError(f"位置应该包含 3 个坐标")
            return (int(parts[0]), int(parts[1]), int(parts[2]))
        except Exception as e:
            print(f"⚠️  警告: 无法解析位置 '{param_str}': {e}")
            return (0, 0, 0)
    
    # ==================== 信息查询方法 ====================
    
    def get_frame(self) -> int:
        """获取当前时间帧"""
        return self.current_frame
    
    def get_agent_count(self) -> int:
        """获取当前在线 agent 数量"""
        return len(self.agents)
    
    def get_agent_list(self) -> list:
        """获取所有 agent 名称列表"""
        return list(self.agents.keys())
    
    def print_status(self):
        """打印系统状态"""
        print(f"\n{'='*70}")
        print(f"🎮 Controller 状态")
        print(f"{'='*70}")
        print(f"⏰ 当前帧: {self.current_frame}")
        print(f"👥 在线 Agent: {len(self.agents)}")
        print(f"📍 Agent 位置:")
        for name, agent in self.agents.items():
            if agent.is_logged_in:
                print(f"   - {name}: {agent.pos} | ❤️ {agent.health} | ⚔️ {agent.attack_power}")
        print(f"{'='*70}\n")
    
    # ==================== 清理方法 ====================
    
    def shutdown(self):
        self._thread_pool.shutdown(wait=False)
        
        # 释放 Cython 寻路缓冲区
        try:
            from Framework.L0_utils.astar_core.astar_core import cleanup_buffers
            cleanup_buffers()
        except ImportError:
            pass
        
        agent_names = list(self.agents.keys())
        for name in agent_names:
            try:
                self.logout_agent(name)
            except:
                pass

    
    def __del__(self):
        """析构函数：确保资源被清理"""
        try:
            self.shutdown()
        except:
            pass