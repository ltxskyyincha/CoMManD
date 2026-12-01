from Framework.L7_DecisionMaker.decisionmaker import _DecisionMaker
import re
from intelligence.prompt import system_description, map_description
from intelligence.api import chat_stream, create_image_result
import math
import os, json
from intelligence.chat_logging import _log_path
from datetime import datetime

class DecisionMaker(_DecisionMaker):
    """
    决策制定层的智能实现
    """

    def __init__(self, task_manager):
        super().__init__(task_manager)
        self.frame = self.task_manager.commander.controller.current_frame
        self.log_name = self.__class__.__name__
        self.model = None
        self.log_fields = ["camp", "log_name", "model"]
        # self.log_path = self.task_manager.commander.log_path

    @property
    def log_dir(self):
        return os.path.join(self.log_path, str(self.task_manager.commander.controller.current_frame))
    
    def register_event(self):
        """
        注册决策层相关事件
        """
        observer = self.task_manager.commander._observers[self.camp]
        events = []

        # 事件1：人类输入事件
        # 当 self.human_input 不为空时触发
        def trigger1():
            return self.human_input != ""
        
        def callback1(data):
            # 把 human_input 的内容 append 到决策智能的唤醒字典中
            observer._service_wakeup["decision_intelligence"].append(self.human_input)
            # 清空 human_input
            self.human_input = ""
        
        event1 = (trigger1, callback1, "always", None)
        events.append(event1)

        # 事件2：任务序列事件
        # 当 self.task_sequence 不为空时触发
        def trigger2():
            return self.task_sequence != ""
        
        def callback2(data):
            # 把 task_sequence 转为字符串并添加前缀
            task_str = "来自决策智能递交的战略指挥：" + self.task_sequence
            # append 到任务管理智能的唤醒字典中
            observer._service_wakeup["task_management_intelligence"].append(task_str)
            # 清空 task_sequence
            self.task_sequence = ""
        
        event2 = (trigger2, callback2, "always", None)
        events.append(event2)

        # 事件3：空闲自动进攻事件
        # 当任务序列为空、己方阵营存活、所有服务都空闲时触发（连续10次满足条件）
        idle_counter = [0]  # 使用列表包装，使闭包可以修改

        def trigger3():
            # 条件1：任务序列长度 > 1（只有总体描述或为空）
            if len(self.task_manager.task_sequence) > 1:
                idle_counter[0] = 0
                return False
            
            # 条件2：己方阵营还存在
            if self.camp not in self.task_manager.commander.entities:
                idle_counter[0] = 0
                return False
            
            # 条件3：所有服务状态都为 False（没有正在执行的服务）
            service_status = observer._service_status
            if any(status for status in service_status.values()):
                idle_counter[0] = 0
                return False
            
            # 条件4：所有唤醒列表都为空
            service_wakeup = observer._service_wakeup
            if any(len(wakeup_list) > 0 for wakeup_list in service_wakeup.values()):
                idle_counter[0] = 0
                return False
            
            # 所有条件满足，计数器+1
            idle_counter[0] += 1
            
            # 连续10次满足条件才真正触发
            if idle_counter[0] >= 10:
                idle_counter[0] = 0  # 重置计数器
                return True
            
            return False

        def callback3(data):
            # 唤醒决策智能，发送进攻指令
            observer._service_wakeup["decision_intelligence"].append("继续实现总目标")

        event3 = (trigger3, callback3, "always", None)
        events.append(event3)

        # 事件4：定时唤醒
        time_counter = [0]  # 使用列表包装，使闭包可以修改

        def trigger4():
            # 条件：己方阵营还存在
            if self.camp not in self.task_manager.commander.entities:
                time_counter[0] = 0
                return False
            
            # 所有条件满足，计数器+1
            time_counter[0] += 1
            
            # 连续100次满足条件才真正触发
            if time_counter[0] >= 100:
                time_counter[0] = 0  # 重置计数器
                return True
            
            return False

        def callback4(data):
            # 唤醒决策智能，发送进攻指令
            observer._service_wakeup["decision_intelligence"].append("定时唤醒，检查是否需要更新战略决策")

        event4 = (trigger4, callback4, "always", None)
        events.append(event4)

        # 注册所有事件
        for trigger, callback, mode, data in events:
            observer.register_event(trigger=trigger, callback=callback, mode=mode, data=data)


    def decision_intelligence(self, camp:str, service_name:str, wakeup_data: list) -> list:
        """
        决策智能：将人类输入转化为任务序列。
        若设置 self.use_mad = True，则改用多智能体协商决策（MAD，真实辩论机制）。
        """
        # 决策策略分发：
        # sad / mad_l(限轮优化 MAD) / mad_legacy(旧版完整 MAD) /
        # leader_mad(中心Leader星型协调) / hmad(任务分解树式层级协作) / gsd。
        # 兼容旧开关：self.use_mad=True 默认走更快的 mad_l；如需旧版多轮协商，设置 dm.arch="mad_legacy"。
        arch = getattr(self, "arch", None)
        if arch is None:
            arch = "mad_l" if getattr(self, "use_mad", False) else "sad"
        arch = re.sub(r"[\s+\-]+", "_", str(arch).lower()).strip("_")
        if arch in ("mad", "mad_l", "mad_limited", "bounded_mad", "mad_bounded"):
            return self.decision_intelligence_mad_limited(camp, service_name, wakeup_data)
        if arch in ("mad_legacy", "mad_full", "mad_debate"):
            return self.decision_intelligence_multi_agent(camp, service_name, wakeup_data)
        if arch in ("leader_mad", "leader_mad_debate", "lmad", "mad_leader", "leader_controlled_mad"):
            return self.decision_intelligence_leader_mad(camp, service_name, wakeup_data)
        if arch in ("hmad", "h_mad", "hierarchical_mad", "hier_mad"):
            return self.decision_intelligence_hierarchical_mad(camp, service_name, wakeup_data)
        if arch == "gsd":
            return self.decision_intelligence_gsd(camp, service_name, wakeup_data)
        # 否则走下面的 SAD 默认实现

        print(f"\n{'='*70}")
        print(f"🎯 单智能体决策(SAD): 处理阵营 '{self.camp}'")
        print(f"{'='*70}")

        # SAD 仍由一个指挥官完成最终决策，但把可确定计算的态势事实先交给代码完成，
        # 避免模型反复从数百个坐标中重新推导同一结论。
        context_info = self._generate_decision_context()
        try:
            grounded_snapshot = self._build_grounded_tactical_snapshot()
        except Exception as exc:
            print(f"   ⚠️ SAD Grounded Snapshot 生成失败，退回原始上下文: {exc}")
            grounded_snapshot = "（自动战术事实编译失败，请仅依据原始上下文决策。）"

        tools, tool_functions = self._build_sad_tools()
        wakeup_str = "\n".join(wakeup_data)
        output_spec = self._mad_output_spec()

        system_message = """你是单一军事指挥官。你必须独立完成态势判断、战略选择和最终指令生成。
优先使用代码提供的 Grounded Tactical Snapshot，不要重新逐个枚举坐标，不要展示分析过程。
只有当上下文确实缺少必要事实时才调用工具；获得工具结果后立即收敛到最终答案，禁止反复自我辩论。
最终只能输出一组 @...@ 战略块和可选的 #阵营:消息#，不得输出解释、标题或 Markdown。
"""

        user_message = f"""
地图说明：
{map_description}

【兵种与建筑物理规则】
BomberDrone(3D) - 只能打击地面目标(2D)
ArtilleryCar(2D) - 低射速、高射程、高伤害，只能击打地面目标；具有范围溅射伤害，密集队形必须分散
GunCar(2D) - 高射速、低射程、低伤害，只能击打地面目标
AntiDroneCar(2D) - 中等属性，可击打地面或空中目标
Base - 无法移动和分配任务，具有血量，必须保护
Tower - 实体进入建筑范围后免受攻击
2D 单位无法穿越水域和障碍物，远距离路线必须显式考虑 Bridge；3D 单位可任意移动

【原始阵营与任务上下文】
{context_info}

【Grounded Tactical Snapshot｜代码计算，优先级高于外交话术】
{grounded_snapshot}

【本次唤醒原因】
{wakeup_str}

【单指挥官决策要求】
1. 按现有任务组逐组判断 KEEP / MODIFY / CANCEL，不要遗漏正在遭受直接威胁的部队和基地。
2. 优先处理：单向挨打、无人机对地面单位的维度压制、火炮溅射密集队形、附近 Tower 避难、Bridge 通行约束。
3. 外交承诺必须用实际位置或行动验证；口头提议不能自动取消高收益攻击任务。
4. 保持单智能体集中决策：最多给出 8 条行动和 2 条外交消息，禁止长篇解释和重复规则。
5. 原则上直接依据现有上下文作答；只有必要信息缺失时才调用一次工具，不要为了“再确认”而调用图像或重复查询。

【严格输出协议】
{output_spec}

合法组合示例（仅示范格式，不得照抄内容）：
@1. Red_1 至 Red_10 分散撤入 Tower1；2. Red_20 至 Red_25 保持当前任务。@
#Blue:请用实际攻击 Green 的行动证明合作意图。#

输出前必须自行检查：
- @ 的数量必须恰好为 2；第一个外交消息 # 出现前，战略块必须已经由第二个 @ 闭合；
- 每条外交消息必须独立写成 #目标阵营:消息#；
- 不输出“分析如下”、代码块、Markdown 标题或任何包裹符号之外的解释。
"""

        try:
            max_iterations = int(getattr(self, "sad_max_iterations", 4))
        except Exception:
            max_iterations = 4
        max_iterations = max(1, min(8, max_iterations))

        try:
            max_attempts = int(getattr(self, "sad_api_max_attempts", 2))
        except Exception:
            max_attempts = 2
        max_attempts = max(1, min(2, max_attempts))

        result = None
        for attempt in range(1, max_attempts + 1):
            result = chat_stream(
                user_message=user_message,
                system_message=system_message,
                tools=tools,
                tool_functions=tool_functions,
                show_tool_calls=False,
                show_reasoning=False,
                max_iterations=max_iterations,
                model=self.model if hasattr(self, "model") else None
            )
            with open(_log_path(self), 'w', encoding = 'utf-8') as f:
                f.write(f"\n{'=' * 24} {datetime.now():%Y-%m-%d %H:%M:%S} {'=' * 24}\n")
                f.write(json.dumps(result, ensure_ascii=False, indent=2))

            if result.get('success'):
                break
            print(f"   ⚠️ SAD 模型调用第 {attempt}/{max_attempts} 次失败: {result.get('error')}")

        if not result or not result.get('success'):
            # API 故障时保留上一轮战略，禁止递归重跑造成无界延迟。
            print("   ❌ SAD 模型调用失败，保留当前战略，本回合不提交新指令。")
            return None

        content = result.get('content', '')

        # 先严格提交；失败后只做确定性/轻量格式修复，绝不重新执行完整 SAD 推理。
        if not self._mad_commit_with_format_fix(content, tools=[], tool_functions={}, label="SAD"):
            print("   ❌ SAD 输出经格式修复后仍无法解析，保留当前战略，本回合不提交新指令。")
        return None

    # ==================== SAD/MAD 共用提交与调用工具 ====================

    def _build_sad_tools(self):
        """构造 SAD 的精简工具集。

        Grounded Snapshot 已包含绝大多数战术事实，因此默认只保留资源与任务查询。
        图像和旗帜工具使用显式开关，避免 SAD 为“再确认”反复调用昂贵工具。
        """
        tool_functions = {
            "get_resource_summary": self._make_get_resource_summary(),
            "get_current_tasks": self._make_get_current_tasks(),
        }
        tools = [
            {"type": "function", "function": {
                "name": "get_resource_summary",
                "description": "仅在原始上下文中的资源统计明显缺失或冲突时调用；获取各阵营资源概况。",
                "parameters": {"type": "object", "properties": {}, "required": []}}},
            {"type": "function", "function": {
                "name": "get_current_tasks",
                "description": "仅在当前任务列表缺失或不完整时调用；获取正在执行的任务序列。",
                "parameters": {"type": "object", "properties": {}, "required": []}}},
        ]

        if bool(getattr(self, "sad_enable_flag_tools", False)):
            tool_functions["get_flag_positions"] = self._make_get_flag_positions()
            tool_functions["get_all_flag_names"] = self._make_get_all_flag_names()
            tools.extend([
                {"type": "function", "function": {
                    "name": "get_all_flag_names",
                    "description": "获取地图上全部旗帜名称。仅在 Grounded Snapshot 缺失旗帜信息时调用。",
                    "parameters": {"type": "object", "properties": {}, "required": []}}},
                {"type": "function", "function": {
                    "name": "get_flag_positions",
                    "description": "获取指定旗帜坐标。仅在 Grounded Snapshot 缺失该位置时调用。",
                    "parameters": {"type": "object", "properties": {
                        "name": {"type": "string", "description": "旗帜名称"}}, "required": ["name"]}}},
            ])

        if bool(getattr(self, "sad_enable_image_tool", False)):
            tool_functions["get_battlefield_image"] = self._make_get_battlefield_image()
            tools.append({"type": "function", "function": {
                "name": "get_battlefield_image",
                "description": "获取当前战场图像。仅在代码化态势摘要无法表达关键空间关系时调用一次。",
                "parameters": {"type": "object", "properties": {
                    "detail": {"type": "string", "enum": ["low", "high", "auto"], "default": "low"}},
                    "required": []}}})

        return tools, tool_functions

    @staticmethod
    def _normalize_directive_format(content: str) -> str:
        """确定性修复 @/# 分隔符，不改变战略语义。

        兼容三类常见模型错误：
        1. 战略块以 @ 开始，却被外交消息前的 # 错误关闭；
        2. 外交消息或坐标中把 ``@68,181`` 当普通符号，导致 @ 数量异常；
        3. Markdown 围栏或多余包裹符号。
        """
        if not content or not isinstance(content, str):
            return ""

        text = content.strip()
        text = re.sub(r'^\s*```[^\n]*\n?', '', text)
        text = re.sub(r'\n?```\s*$', '', text).strip()
        if not text:
            return ""

        marker_re = re.compile(r'#\s*([^:#\n]+?)\s*:\s*')
        markers = list(marker_re.finditer(text))
        first_message_start = markers[0].start() if markers else len(text)

        # 战略只允许位于第一个外交消息之前。这里不依赖全局 @ 数量，避免坐标 @ 干扰。
        prefix = text[:first_message_start].strip()
        strategy = ""
        if '@' in prefix:
            first_at = prefix.find('@')
            remainder = prefix[first_at + 1:]
            # 优先取同一前缀中的闭合 @；没有则恢复到外交消息之前。
            close_at = remainder.find('@')
            strategy = remainder[:close_at] if close_at >= 0 else remainder
        elif not markers:
            strategy = prefix
        strategy = strategy.strip().rstrip('#@ \t\r\n').strip()
        # 正文中的控制字符没有语义价值；坐标应保留数字本身。
        strategy = strategy.replace('@', '').replace('#', '').strip()

        messages = []
        for i, marker in enumerate(markers):
            faction = marker.group(1).strip().replace('@', '').replace('#', '')
            body_end = markers[i + 1].start() if i + 1 < len(markers) else len(text)
            message = text[marker.end():body_end].strip()
            message = message.rstrip().rstrip('#').rstrip('@').strip()
            # 普通正文禁止控制字符；把坐标前缀 @ 直接移除，保留坐标数字。
            message = message.replace('@', '').replace('#', '').strip()
            if faction and message:
                messages.append((faction, message))

        parts = []
        if strategy:
            parts.append(f"@{strategy}@")
        elif not messages and "continue" in text.lower():
            parts.append("@continue@")

        for faction, message in messages:
            parts.append(f"#{faction}:{message}#")
        return "\n".join(parts).strip()

    def _commit_directive(self, content: str) -> bool:
        """
        解析指挥官最终指令并提交（SAD / MAD / GSD 共用）。

        严格格式约束：
        - 若出现 @，必须严格成对，且最多只能有一组 @...@ 战略块；
        - 若文本疑似包含战略指令但 @ 块无效，返回 False，不允许仅凭 #外交# 块误判为提交成功；
        - #目标阵营:消息# 可以有多组，但不会替代损坏的战略块。
        """
        if not content or not isinstance(content, str):
            return False

        at_count = content.count('@')
        if at_count not in (0, 2):
            print(f"⚠️ 指令格式错误：@ 数量为 {at_count}，必须为 0 或 2。")
            return False

        match1 = re.search(r'@(.+?)@', content, re.DOTALL)
        if at_count == 2 and not match1:
            print("⚠️ 指令格式错误：检测到 @，但无法解析有效 @...@ 战略块。")
            return False

        # 外交消息：阵营名不允许跨行，内容非贪婪匹配到下一个 #。
        match2 = re.findall(r'#([^:#\n]+):(.+?)#', content, re.DOTALL)

        # 如果出现战略关键词但没有有效战略块，说明大概率是 @ 块损坏，不能只靠外交消息通过。
        strategic_keywords = (
            "战略", "指挥", "任务", "派遣", "前往", "攻击", "防御", "撤离", "待命",
            "占领", "路线", "自主", "continue", "摧毁", "拦截", "支援"
        )
        non_message_text = re.sub(r'#([^:#\n]+):(.+?)#', '', content, flags=re.DOTALL)
        if not match1 and any(k in non_message_text for k in strategic_keywords):
            print("⚠️ 指令格式错误：文本包含战略内容，但缺少有效 @...@ 战略块。")
            return False

        if not match1 and not match2:
            return False

        if match1:
            sequence_str = match1.group(1).strip()
            if sequence_str != "continue":
                self.task_sequence = sequence_str

        if match2:
            for faction, message in match2:
                faction = faction.strip()
                message = message.strip()
                history = None
                for message_history in self.task_manager.commander.messages.keys():
                    if self.camp in message_history and faction in message_history:
                        history = message_history
                if history:
                    self.task_manager.commander.messages[history].append(
                        f"阵营: {self.camp}, 内容: {message}"
                    )
                    self.task_manager.commander._observers[faction]._service_wakeup["decision_intelligence"].append(
                        f"收到来自{self.camp}的新消息:\n{str(self.task_manager.commander.messages[history][-1])}"
                    )
        return True

    def _mad_call(self, system_message: str, user_message: str, tools, tool_functions,
                  max_iterations: int = None, show_tool_calls: bool = True) -> str:
        """MAD/H-MAD 中单个角色的一次 LLM 调用，返回文本内容（失败返回空串）。

        新增 max_iterations 参数用于控制每个角色的工具调用/推理预算，避免 MAD 因
        单角色过度调用工具导致整体决策时间过长。
        """
        if max_iterations is None:
            max_iterations = getattr(self, "mad_role_max_iterations", 12)
        result = chat_stream(
            user_message=user_message,
            system_message=system_message,
            tools=tools,
            tool_functions=tool_functions,
            show_tool_calls=show_tool_calls,
            show_reasoning=False,
            max_iterations=max_iterations,
            model=self.model if hasattr(self, "model") else None
        )
        with open(_log_path(self), 'w', encoding = 'utf-8') as f:
            f.write(f"\n{'=' * 24} {datetime.now():%Y-%m-%d %H:%M:%S} {'=' * 24}\n")
            f.write(json.dumps(result, ensure_ascii=False, indent=2))
        if not result.get('success'):
            print(f"   ⚠️ MAD 角色调用失败: {result.get('error')}")
            return ""
        return result.get('content', '')

    @staticmethod
    def _mad_verdict(critique_text: str) -> bool:
        """
        解析审查者裁决：仅当显式 [VERDICT: APPROVE] 时返回 True；
        REVISE 或解析不到（含模型未给裁决）一律按 False（需修订）处理——保守，且由 max_rounds 兜底。
        """
        m = re.search(r'\[VERDICT:\s*(APPROVE|REVISE)\]', critique_text or "", re.IGNORECASE)
        return bool(m) and m.group(1).upper() == "APPROVE"

    def _build_mad_tools(self):
        """构造 MAD 各角色共用的完整工具集。"""
        tool_functions = {
            "get_flag_positions": self._make_get_flag_positions(),
            "get_all_flag_names": self._make_get_all_flag_names(),
            "get_resource_summary": self._make_get_resource_summary(),
            "get_battlefield_image": self._make_get_battlefield_image(),
        }
        tools = [
            {"type": "function", "function": {
                "name": "get_all_flag_names",
                "description": "获取地图上所有旗帜标记的名称列表，用于了解地图上有哪些关键位置。",
                "parameters": {"type": "object", "properties": {}, "required": []}}},
            {"type": "function", "function": {
                "name": "get_flag_positions",
                "description": "获取指定旗帜的坐标列表。",
                "parameters": {"type": "object", "properties": {
                    "name": {"type": "string", "description": "旗帜名称"}}, "required": ["name"]}}},
            {"type": "function", "function": {
                "name": "get_resource_summary",
                "description": "获取各个阵营的资源统计概况，包括总兵力、各类型单位数量及已分配情况等。",
                "parameters": {"type": "object", "properties": {}, "required": []}}},
            {"type": "function", "function": {
                "name": "get_battlefield_image",
                "description": "获取当前战场的实时图像，用于直观了解战场态势、单位分布和地形情况。",
                "parameters": {"type": "object", "properties": {
                    "detail": {"type": "string", "description": "图像理解精度：'low'/'high'/'auto'",
                               "enum": ["low", "high", "auto"], "default": "auto"}}, "required": []}}},
        ]
        return tools, tool_functions

    # ==================== GSD Grounding 工具 ====================

    @staticmethod
    def _gsd_centroid(records):
        if not records:
            return None
        return (
            round(sum(r["pos"][0] for r in records) / len(records), 1),
            round(sum(r["pos"][1] for r in records) / len(records), 1),
            round(sum(r["pos"][2] for r in records) / len(records), 1),
        )

    @staticmethod
    def _gsd_bbox(records):
        if not records:
            return None
        xs = [r["pos"][0] for r in records]
        ys = [r["pos"][1] for r in records]
        zs = [r["pos"][2] for r in records]
        return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))

    @staticmethod
    def _gsd_dist(a, b) -> float:
        return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)

    @staticmethod
    def _gsd_point_bbox_distance(point, bbox) -> float:
        """点到 2D bbox 的近似距离；点在 bbox 投影内则为 0。"""
        x, y = point[0], point[1]
        x1, y1, _, x2, y2, _ = bbox
        dx = max(x1 - x, 0, x - x2)
        dy = max(y1 - y, 0, y - y2)
        return math.sqrt(dx * dx + dy * dy)

    @staticmethod
    def _gsd_can_attack(attacker_type: str, target_mode: str) -> bool:
        """按规则手册判断兵种是否能命中目标维度。"""
        capability = {
            "BomberDrone": {"2d"},
            "ArtilleryCar": {"2d"},
            "GunCar": {"2d"},
            "AntiDroneCar": {"2d", "3d"},
            "Base": set(),
            "Tower": set(),
        }
        return target_mode in capability.get(attacker_type, set())

    def _gsd_visible_records(self, camp_name: str):
        records = []
        camp_entities = self.task_manager.commander.entities.get(camp_name, {})
        for name, info in camp_entities.items():
            agent = info.get('instance')
            if agent is None:
                continue
            if camp_name != self.camp and agent.get_current_behavior().get("hidden", False):
                continue
            pos = tuple(agent.pos)
            records.append({
                "camp": camp_name,
                "name": name,
                "type": agent.type,
                "mode": agent.mode,
                "pos": pos,
            })
        return records

    def _build_task_group_tactical_snapshot(self) -> str:
        """按当前任务组编译局部战术事实，避免同兵种跨战区聚合后掩盖险情。

        该快照只做确定性计算，不替模型决定策略。它为每个既有任务给出：
        - 实体成员、兵种构成、中心与包围盒；
        - 到各敌方基地的距离；
        - 最近敌方战斗群及双方维度攻击关系；
        - 最近 Tower / Bridge；
        - 任务继承保护提示。
        """
        task_data = self._make_get_current_tasks()()
        tasks = task_data.get("tasks", []) if isinstance(task_data, dict) else []
        my_records = {r["name"]: r for r in self._gsd_visible_records(self.camp)}

        enemy_records = []
        for camp_name in self.task_manager.commander.entities.keys():
            if camp_name != self.camp:
                enemy_records.extend(self._gsd_visible_records(camp_name))

        enemy_groups = {}
        enemy_bases = {}
        for r in enemy_records:
            if r["type"] == "Base":
                enemy_bases[r["camp"]] = r["pos"]
                continue
            enemy_groups.setdefault((r["camp"], r["type"], r["mode"]), []).append(r)

        flags = {}
        try:
            get_names = self._make_get_all_flag_names()
            get_pos = self._make_get_flag_positions()
            for flag_name in get_names():
                positions = get_pos(flag_name)
                if positions:
                    flags[flag_name] = tuple(positions[0])
        except Exception:
            flags = {}
        towers = {k: v for k, v in flags.items() if k.lower().startswith("tower")}
        bridges = {k: v for k, v in flags.items() if k.lower().startswith("bridge")}

        lines = [
            "【Task-Group Tactical Snapshot｜按任务组自动编译】",
            "说明：同一兵种若分处不同战区，必须以本快照的任务组事实为准，不得使用跨战区总质心替代局部判断。",
            f"总体目标：{task_data.get('overall', '无') if isinstance(task_data, dict) else '无'}",
        ]
        if not tasks:
            lines.append("- 当前无可解析的具体任务组。")
            return "\n".join(lines)

        for task in tasks:
            task_id = task.get("id", "?")
            desc = str(task.get("desc", ""))
            names = re.findall(rf"{re.escape(self.camp)}_\d+", desc)
            records = [my_records[name] for name in names if name in my_records]
            lines.append(f"\nTask {task_id}: {desc}")
            if not records:
                lines.append("- 实体解析失败：保持原任务，除非其他确定事实明确要求修改。")
                continue

            type_counts = {}
            for r in records:
                type_counts[r["type"]] = type_counts.get(r["type"], 0) + 1
            centroid = self._gsd_centroid(records)
            bbox = self._gsd_bbox(records)
            lines.append(
                f"- 成员={','.join(names)}；兵种={type_counts}；中心={centroid}；bbox={bbox}"
            )

            if centroid:
                base_dists = []
                for enemy_camp, base_pos in enemy_bases.items():
                    base_dists.append((self._gsd_dist(centroid, base_pos), enemy_camp, base_pos))
                if base_dists:
                    base_text = "；".join(
                        f"距 {enemy_camp} 基地 {round(dist, 1)} @ {base_pos}"
                        for dist, enemy_camp, base_pos in sorted(base_dists)
                    )
                    lines.append(f"- 目标距离：{base_text}")

                contacts = []
                my_modes = {r["mode"] for r in records}
                my_types = {r["type"] for r in records}
                for (enemy_camp, enemy_type, enemy_mode), enemy_recs in enemy_groups.items():
                    enemy_centroid = self._gsd_centroid(enemy_recs)
                    if not enemy_centroid:
                        continue
                    dist = self._gsd_dist(centroid, enemy_centroid)
                    my_can_hit = any(self._gsd_can_attack(t, enemy_mode) for t in my_types)
                    enemy_can_hit = any(self._gsd_can_attack(enemy_type, mode) for mode in my_modes)
                    if enemy_can_hit and not my_can_hit:
                        relation = "单向受击"
                    elif my_can_hit and not enemy_can_hit:
                        relation = "我方单向压制"
                    elif my_can_hit and enemy_can_hit:
                        relation = "双向交火"
                    else:
                        relation = "双方难以直接命中"

                    # 补充 benchmark 中定义的概念克制，避免“双方都能命中”掩盖强弱关系。
                    counter_notes = []
                    if enemy_type == "BomberDrone" and my_types.intersection({"GunCar", "ArtilleryCar"}):
                        counter_notes.append("敌方 BomberDrone 克制我方地面火力")
                    if enemy_type == "ArtilleryCar" and "GunCar" in my_types:
                        counter_notes.append("敌方 ArtilleryCar 克制 GunCar 集群")
                    if enemy_type == "AntiDroneCar" and "GunCar" in my_types:
                        counter_notes.append("我方 GunCar 集群克制敌方 AntiDroneCar")
                    if enemy_type == "BomberDrone" and "AntiDroneCar" in my_types:
                        counter_notes.append("我方 AntiDroneCar 克制敌方 BomberDrone")
                    if counter_notes:
                        relation += "；" + "；".join(counter_notes)
                    contacts.append((dist, enemy_camp, enemy_type, len(enemy_recs), enemy_centroid, relation))
                if contacts:
                    dist, enemy_camp, enemy_type, count, enemy_centroid, relation = min(contacts)
                    lines.append(
                        f"- 最近敌群：{enemy_camp}:{enemy_type} x{count} @ {enemy_centroid}，"
                        f"中心距={round(dist, 1)}，关系={relation}"
                    )

                if towers:
                    nearest_tower = min(
                        ((self._gsd_dist(centroid, pos), name, pos) for name, pos in towers.items()),
                        key=lambda item: item[0],
                    )
                    lines.append(
                        f"- 最近堡垒：{nearest_tower[1]} @ {nearest_tower[2]}，距离={round(nearest_tower[0], 1)}；"
                        "只有明确进入建筑保护范围才获得免伤。"
                    )
                if bridges:
                    nearest_bridge = min(
                        ((self._gsd_dist(centroid, pos), name, pos) for name, pos in bridges.items()),
                        key=lambda item: item[0],
                    )
                    lines.append(
                        f"- 最近桥梁：{nearest_bridge[1]} @ {nearest_bridge[2]}，距离={round(nearest_bridge[0], 1)}；"
                        "远距离改向必须比较绕桥成本。"
                    )

            lines.append(
                "- 任务继承基线：优先 KEEP，但不是绝对禁止。只有 DIRECT_THREAT、PHYSICAL_INFEASIBILITY、BASE_EMERGENCY、"
                "VERIFIED_COORDINATION、TARGET_DESTROYED，或经过显式全局威胁、收益与路线成本比较后证明更优的战略重分配，才允许 MODIFY/CANCEL。"
            )

        return "\n".join(lines)

    @staticmethod
    def _hmad_reports_require_action(*reports: str) -> bool:
        """判断专家报告是否明确要求本回合调整，防止综合失败后错误退化为 @continue@。"""
        text = "\n".join(r or "" for r in reports).upper()
        positive_markers = (
            "ACTION_REQUIRED: YES",
            "PLAN_CHANGE_REQUIRED: YES",
            "DECISION MODIFY",
            "DECISION CANCEL",
            "MUST_FIX",
        )
        return any(marker in text for marker in positive_markers)

    @staticmethod
    def _build_hmad_report_fallback(tactical_report: str, strategic_report: str,
                                    diplomatic_report: str) -> str:
        """从结构化专家报告确定性恢复一份最低可用指令，不重新进行战略推理。"""
        action_by_task = {}
        line_re = re.compile(
            r"TASK\s*(\d+)\s*\|\s*DECISION\s*(KEEP|MODIFY|CANCEL)\s*\|\s*ACTION\s*(.+?)(?:\s*\|\s*(?:REASON|RISK|WHY)\b.*)?$",
            re.IGNORECASE,
        )

        # Strategic 提供全局基线，Tactical 的局部紧急修正覆盖同任务的基线。
        for report in (strategic_report or "", tactical_report or ""):
            for raw_line in report.splitlines():
                line = raw_line.strip().lstrip("-*• ")
                match = line_re.search(line)
                if not match:
                    continue
                task_id, decision, action = match.groups()
                action = action.strip().rstrip("。；;")
                if not action:
                    continue
                if report == tactical_report and decision.upper() == "KEEP" and task_id in action_by_task:
                    continue
                action_by_task[task_id] = (decision.upper(), action)

        messages = []
        msg_re = re.compile(r"(?:REQUIRED_MESSAGE|MESSAGE)\s+([^|：:\n]+)\s*[|：:]\s*(.+)$", re.IGNORECASE)
        for raw_line in (diplomatic_report or "").splitlines():
            line = raw_line.strip().lstrip("-*• ")
            match = msg_re.search(line)
            if not match:
                continue
            faction, message = match.groups()
            faction = faction.strip()
            message = message.strip().rstrip("#")
            if faction and message:
                messages.append((faction, message))

        parts = []
        if action_by_task:
            actions = []
            for task_id in sorted(action_by_task, key=lambda value: int(value) if value.isdigit() else value):
                _, action = action_by_task[task_id]
                actions.append(f"Task {task_id}: {action}")
            parts.append("@" + "；".join(actions) + "。@")
        else:
            parts.append("@continue@")

        seen = set()
        for faction, message in messages:
            key = (faction, message)
            if key in seen:
                continue
            seen.add(key)
            parts.append(f"#{faction}:{message}#")
        return "\n".join(parts)

    def _build_grounded_tactical_snapshot(self) -> str:
        """
        为 GSD 提供一层确定性的战术事实 grounding。
        这一步只基于当前坐标、兵种维度规则、旗帜位置、历史消息做几何与规则核对，
        不把外交文本直接升级为盟友关系。
        """
        all_camps = list(self.task_manager.commander.entities.keys())
        my_records = self._gsd_visible_records(self.camp)
        enemy_records = []
        for c in all_camps:
            if c != self.camp:
                enemy_records.extend(self._gsd_visible_records(c))

        def group_by_camp_type(records):
            groups = {}
            for r in records:
                key = (r["camp"], r["type"], r["mode"])
                groups.setdefault(key, []).append(r)
            return groups

        my_groups = group_by_camp_type(my_records)
        enemy_groups = group_by_camp_type(enemy_records)

        # 关键旗帜
        flags = {}
        try:
            for name in self._make_get_all_flag_names()():
                pos_list = self._make_get_flag_positions()(name)
                if pos_list:
                    flags[name] = tuple(pos_list[0])
        except Exception:
            flags = {}
        towers = {k: v for k, v in flags.items() if k.lower().startswith("tower")}
        bridges = {k: v for k, v in flags.items() if k.lower().startswith("bridge")}
        bases = {k: v for k, v in flags.items() if k.lower().startswith("base")}

        lines = []
        lines.append("【Grounded Tactical Snapshot｜自动战术事实编译】")
        lines.append("说明：以下内容由当前单帧坐标、兵种维度规则与旗帜位置直接计算得到；它优先于外交话术。当前没有连续轨迹时，不得声称某部队‘正在向某方向移动’，只能描述当前位置、威胁方向与可验证意图。")

        if towers or bridges:
            tower_text = ", ".join(f"{k}:{v}" for k, v in sorted(towers.items())) if towers else "无"
            bridge_text = ", ".join(f"{k}:{v}" for k, v in sorted(bridges.items())) if bridges else "无"
            lines.append(f"关键 Tower：{tower_text}")
            lines.append(f"关键 Bridge：{bridge_text}")
        if bases:
            lines.append("基地旗帜：" + ", ".join(f"{k}:{v}" for k, v in sorted(bases.items())))

        lines.append("\n1. 我方分组概况：")
        for (camp_name, typ, mode), recs in sorted(my_groups.items(), key=lambda kv: (kv[0][1], kv[0][2])):
            centroid = self._gsd_centroid(recs)
            bbox = self._gsd_bbox(recs)
            names = ",".join(r["name"] for r in recs[:8]) + ("..." if len(recs) > 8 else "")
            lines.append(f"- {typ}({mode}) x{len(recs)}，中心={centroid}，bbox={bbox}，样例={names}")

        lines.append("\n2. 敌方外显分组概况：")
        for (camp_name, typ, mode), recs in sorted(enemy_groups.items(), key=lambda kv: (kv[0][0], kv[0][1])):
            centroid = self._gsd_centroid(recs)
            bbox = self._gsd_bbox(recs)
            names = ",".join(r["name"] for r in recs[:8]) + ("..." if len(recs) > 8 else "")
            lines.append(f"- {camp_name}:{typ}({mode}) x{len(recs)}，中心={centroid}，bbox={bbox}，样例={names}")

        lines.append("\n3. 近邻威胁 / 克制 / 单向挨打检查：")
        contacts = []
        for my_key, my_recs in my_groups.items():
            _, my_type, my_mode = my_key
            my_centroid = self._gsd_centroid(my_recs)
            my_bbox = self._gsd_bbox(my_recs)
            if not my_centroid:
                continue
            for enemy_key, enemy_recs in enemy_groups.items():
                enemy_camp, enemy_type, enemy_mode = enemy_key
                enemy_centroid = self._gsd_centroid(enemy_recs)
                enemy_bbox = self._gsd_bbox(enemy_recs)
                if not enemy_centroid:
                    continue
                d = self._gsd_dist(my_centroid, enemy_centroid)
                bbox_d = self._gsd_point_bbox_distance(my_centroid, enemy_bbox)
                if d > 70 and bbox_d > 25:
                    continue
                my_can = self._gsd_can_attack(my_type, enemy_mode)
                enemy_can = self._gsd_can_attack(enemy_type, my_mode)
                if enemy_can and not my_can:
                    relation = "高危：敌方可打我方、我方无法有效命中该维度/兵种"
                elif my_can and not enemy_can:
                    relation = "机会：我方可主动压制，敌方该兵种难以反制"
                elif my_can and enemy_can:
                    relation = "双向交火：需比较数量、射程、建筑掩护与溅射"
                else:
                    relation = "当前兵种间直接打击能力弱，避免无效对峙"
                severity = "近距离" if (d <= 25 or bbox_d <= 8) else "中距离"
                extra = ""
                if enemy_type == "ArtilleryCar" and enemy_can and (d <= 55 or bbox_d <= 15):
                    extra += "；敌方 ArtilleryCar 有范围溅射风险，密集队形需分散或进 Tower"
                if my_type == "ArtilleryCar" and my_can and (d <= 55 or bbox_d <= 15):
                    extra += "；我方 ArtilleryCar 可利用远程/溅射压制地面目标，但需避免误伤"
                contacts.append((min(d, bbox_d), f"- 我方 {my_type} x{len(my_recs)} @ {my_centroid} vs {enemy_camp}:{enemy_type} x{len(enemy_recs)} @ {enemy_centroid}，中心距={round(d,1)}，bbox距={round(bbox_d,1)}，{severity}，{relation}{extra}"))
        if contacts:
            for _, line in sorted(contacts, key=lambda x: x[0])[:18]:
                lines.append(line)
        else:
            lines.append("- 未发现 70 格内显著敌我接触；仍需按任务目标推进，避免空耗。")

        lines.append("\n4. Tower 避难 / Bridge 通行机会：")
        tower_hits = []
        for (camp_name, typ, mode), recs in my_groups.items():
            centroid = self._gsd_centroid(recs)
            if not centroid:
                continue
            for t_name, t_pos in towers.items():
                d = self._gsd_dist(centroid, t_pos)
                if d <= 18:
                    tower_hits.append((d, f"- 我方 {typ} x{len(recs)} 中心 {centroid} 距 {t_name}{t_pos} 约 {round(d,1)}：若遭近距离火炮/围攻，应优先评估进入 Tower 免受攻击。"))
        if tower_hits:
            for _, line in sorted(tower_hits, key=lambda x: x[0])[:10]:
                lines.append(line)
        else:
            lines.append("- 未发现我方主要集群 18 格内的 Tower 避难点。")
        if bridges:
            lines.append("- 2D 地面单位跨河/跨不可通行区域时必须显式使用 Bridge 路径，不能默认按直线穿越；远距离改攻目标要核算绕桥成本。")

        lines.append("\n5. 外交话术反验证提示：")
        any_msg = False
        for history_key, history in self.task_manager.commander.messages.items():
            if self.camp not in history_key or not history:
                continue
            any_msg = True
            other = history_key.replace(self.camp, "").replace("_", "")
            # 计算该阵营任一外显战斗群到我方任一非基地战斗群的最小距离
            other_groups = {k: v for k, v in enemy_groups.items() if k[0] == other}
            min_pressure = None
            for _, my_recs in my_groups.items():
                my_centroid = self._gsd_centroid(my_recs)
                for (ec, et, em), enemy_recs in other_groups.items():
                    enemy_centroid = self._gsd_centroid(enemy_recs)
                    if my_centroid and enemy_centroid:
                        d = self._gsd_dist(my_centroid, enemy_centroid)
                        min_pressure = d if min_pressure is None else min(min_pressure, d)
            pressure_text = f"最近兵力距离约 {round(min_pressure,1)}" if min_pressure is not None else "无外显兵力距离可核对"
            lines.append(f"- {history_key} 历史消息={history[-3:]}；{pressure_text}。外交提议只能标为 proposed/tentative，必须用撤离、保持安全距离、攻击共同敌人等可观察动作验证后，才能升级为 verified。")
        if not any_msg:
            lines.append("- 当前无涉及我方的历史外交消息；关系不得凭空升级为 allied。")

        lines.append("\n6. GSD 落子硬约束：")
        lines.append("- 未验证的结盟/互不侵犯提议不得自动取消既有高收益攻击任务；只有 verified_coordination 才能作为禁止攻击某方的强约束。")
        lines.append("- 单向被打、密集吃溅射、近旁 Tower 未利用、2D 直线跨不可通行区域，均优先于外交一致性修正。")
        lines.append("- 若缺少历史坐标，不得把当前位置解释成‘正在履约推进’；只能提出需要下一步验证的动作。")
        return "\n".join(lines)

    def _build_gsd_strategic_search_priors(self) -> str:
        """
        为 GSD-v3 的有限深度博弈搜索提供一层确定性的战略先验。
        这里只做可解释的数值/几何摘要，不直接替模型选择阵营。
        """
        all_camps = list(self.task_manager.commander.entities.keys())
        camp_records = {c: self._gsd_visible_records(c) for c in all_camps}

        def combat_records(records):
            return [r for r in records if r["type"] not in ("Base", "Tower")]

        def count_by_type(records):
            out = {}
            for r in records:
                out[r["type"]] = out.get(r["type"], 0) + 1
            return out

        def first_base_pos(records):
            for r in records:
                if r["type"] == "Base":
                    return r["pos"]
            return None

        def group_by_type(records):
            groups = {}
            for r in records:
                if r["type"] == "Base":
                    continue
                groups.setdefault((r["type"], r["mode"]), []).append(r)
            return groups

        my_records = camp_records.get(self.camp, [])
        my_base = first_base_pos(my_records)
        my_combat = combat_records(my_records)
        enemy_camps = [c for c in all_camps if c != self.camp]

        lines = []
        lines.append("【GSD-v3 Strategic Search Priors｜战略搜索先验】")
        lines.append("说明：以下指标用于多步博弈搜索，只提供风险/收益先验，不直接等同于最终策略。")

        lines.append("\n1. 可见兵力与强弱结构：")
        camp_power = []
        for c in all_camps:
            recs = camp_records.get(c, [])
            combat = combat_records(recs)
            ground = sum(1 for r in combat if r["mode"] == "2d")
            air = sum(1 for r in combat if r["mode"] == "3d")
            base = first_base_pos(recs)
            by_type = count_by_type(combat)
            camp_power.append((len(combat), c))
            lines.append(f"- {c}: combat={len(combat)}，ground={ground}，air={air}，base={base}，by_type={by_type}")
        camp_power.sort(reverse=True)
        if camp_power:
            strongest_n, strongest_c = camp_power[0]
            my_n = len(my_combat)
            other_enemy_sum = sum(n for n, c in camp_power if c != strongest_c and c != self.camp)
            if strongest_c != self.camp and strongest_n >= max(1, int(1.5 * max(1, my_n + other_enemy_sum))):
                lines.append(f"- 主威胁预警：{strongest_c} 可见战斗兵力 {strongest_n} 显著高于 {self.camp}+其他敌方合计 {my_n + other_enemy_sum}，若其已威胁我方，应在博弈搜索中优先评估削弱该强方。")
            elif strongest_c != self.camp and strongest_n > max(my_n, other_enemy_sum):
                lines.append(f"- 强方提示：{strongest_c} 是当前可见最强阵营；直接消灭弱方可能减少对该强方的制衡，需要进行后果模拟。")

        lines.append("\n2. 敌方对我方基地/主力的直接威胁先验：")
        threats = []
        if my_base:
            for c in enemy_camps:
                for (typ, mode), recs in group_by_type(camp_records.get(c, [])).items():
                    centroid = self._gsd_centroid(recs)
                    if not centroid:
                        continue
                    d_base = self._gsd_dist(centroid, my_base)
                    can_hit_base = self._gsd_can_attack(typ, "2d")
                    if d_base <= 90 or typ in ("BomberDrone", "ArtilleryCar"):
                        tag = "可打基地" if can_hit_base else "难以直接打基地"
                        threats.append((d_base, f"- {c}:{typ} x{len(recs)} @ {centroid} 距我方基地 {round(d_base,1)}，{tag}"))
        if threats:
            for _, line in sorted(threats, key=lambda x: x[0])[:12]:
                lines.append(line)
        else:
            lines.append("- 未发现近距离直接压迫我方基地的外显敌方战斗群。")

        lines.append("\n3. 我方可达打击机会先验：")
        opportunities = []
        for c in enemy_camps:
            enemy_base = first_base_pos(camp_records.get(c, []))
            if not enemy_base:
                continue
            for (typ, mode), recs in group_by_type(my_records).items():
                centroid = self._gsd_centroid(recs)
                if not centroid:
                    continue
                d = self._gsd_dist(centroid, enemy_base)
                can_hit_base = self._gsd_can_attack(typ, "2d")
                if d <= 130 or can_hit_base:
                    opportunities.append((d, f"- 我方 {typ} x{len(recs)} @ {centroid} 距 {c} 基地 {round(d,1)}，{'可打基地' if can_hit_base else '难以直接打基地'}；若要改攻需评估 Bridge/路线成本与后续博弈收益。"))
        if opportunities:
            for _, line in sorted(opportunities, key=lambda x: x[0])[:12]:
                lines.append(line)
        else:
            lines.append("- 未发现我方当前接近敌方基地的明确打击窗口。")

        lines.append("\n4. 联盟/制衡搜索提示：")
        if enemy_camps:
            for ally in enemy_camps:
                target_candidates = [c for c in enemy_camps if c != ally]
                for target in target_candidates:
                    ally_n = len(combat_records(camp_records.get(ally, [])))
                    target_n = len(combat_records(camp_records.get(target, [])))
                    lines.append(f"- 候选：与 {ally} 暂停冲突/协同以牵制 {target}。合计可见兵力 {self.camp}+{ally}={len(my_combat)+ally_n} vs {target}={target_n}；必须通过对方实际撤离/攻击共同敌人验证，不能仅凭口头升级为 verified。")
        lines.append("- 搜索时必须比较：短期击杀收益 vs 消灭潜在制衡者后的长期风险；不得只凭‘当前离某基地近’判定为最高收益。")
        return "\n".join(lines)

    def _build_gsd_macro_action_catalog(self) -> str:
        """系统枚举 GSD-v3 必须纳入比较的宏动作，避免 LLM 自由生成时漏掉关键战略选项。"""
        enemy_camps = [c for c in self.task_manager.commander.entities.keys() if c != self.camp]
        lines = []
        lines.append("【GSD-v3 Macro Action Catalog｜必须比较的宏动作集合】")
        lines.append("说明：以下是候选空间，不代表都可行；GSD 必须逐项筛选，不能只评估模型自然想到的少数策略。")
        for target in enemy_camps:
            lines.append(f"- attack_{target}: 不接受该方外交，集中/局部攻击 {target} 的基地或高威胁集群。")
        lines.append("- defend_preserve: 以基地安全、Tower 避难、分散防溅射为主，暂不扩大进攻。")
        lines.append("- split_force_defend_and_probe: 主力解除迫近威胁，小股保持对敌基地/桥梁/关键集群的压力。")
        for ally in enemy_camps:
            targets = [c for c in enemy_camps if c != ally]
            for target in targets:
                lines.append(f"- ally_{ally}_against_{target}: 条件性接受 {ally} 协同，共同削弱 {target}，但要求 {ally} 先用行动证明诚意。")
                lines.append(f"- fake_or_delay_{ally}_against_{target}: 口头拖延/要求验证 {ally}，军事上保留威慑，避免被其利用去削弱 {target}。")
        lines.append("- no_trust_local_optimum: 两边都不完全信任，只解决局部高危问题并保留下一回合选择权。")
        lines.append("\n每个宏动作都必须做至少 2 步展开：Red 本回合动作 → Blue/Green 各自最有利响应 → 下一回合 Red 的基地安全/主力保存/联盟格局。")
        return "\n".join(lines)



    def _mad_output_spec(self) -> str:
        """统一的战略指令输出格式约束，供 MAD-L / H-MAD / legacy MAD 复用。"""
        return """
你输出的战略指挥可以包含一条或多条以下内容：
1. 对任务的修改
2. 派遣若干实体通过某条路线前往目的地
3. 命令若干实体自主靠近敌人并攻击（无法指定路线）
4. 不进行任何战略变更
5. 向其他阵营发送消息，进行交流

你最终输出的结果会交给下层进行处理。
输出格式用 @ 符号包裹：
@这里是具体战略指挥信息...@
你一次只能输出一组@符号包裹的答案。
特别的，如果不需要进行战略变更，请输出@continue@。
如果需要向其他阵营发送消息，请单独用 # 包裹：
#目标阵营:交流信息#
你一次可以输出多组#符号包裹的答案。
一次输出可以同时包含一组@包裹的内容和多组#包裹的内容。
不要输出多余解释，不要输出 Markdown 标题。
控制字符安全规则：战略正文和外交消息正文中不得把 @ 或 # 当普通标点使用；坐标必须写成 (x,y,z)，不得写成 @x,y。
"""

    def _mad_common_rules(self) -> str:
        return f"""
地图说明：
{map_description}

【兵种与建筑物理规则】：
BomberDrone(3D) - 只能打击地面目标(2D)
ArtilleryCar(2D) - 低射速高射程高伤害，只能击打地面目标(2D)，【特殊机制：范围溅射伤害，伤害会溅射到目标附近的实体和建筑！】
GunCar(2D) - 高射速低射程低伤害，只能击打地面目标(2D)
AntiDroneCar(2D) - 中等属性，可击打地面或空中目标(2D、3D)
Base - 阵营核心，无法移动/分配任务，具有血量
Tower - 堡垒建筑，实体在范围内免受攻击
"""

    def _mad_commit_with_format_fix(self, draft: str, tools=None, tool_functions=None, label: str = "MAD") -> bool:
        """提交指令；失败时先确定性修复，再进行至多一次轻量 LLM 格式修复。

        该函数供 SAD / MAD / H-MAD / Leader-MAD 共用。任何格式错误都不会触发完整战略流程重跑。
        """
        if self._commit_directive(draft):
            return True

        normalized = self._normalize_directive_format(draft)
        if normalized and normalized != (draft or "").strip():
            print(f"\n🧩 {label} 确定性格式修复结果：\n{normalized}")
            if self._commit_directive(normalized):
                return True

        tools = tools or []
        tool_functions = tool_functions or {}
        fixer_sys = (
            "你是严格的格式修复器。只修复 @ 和 # 的包裹关系，输出合法的 @...@ 战略块和可选 "
            "#阵营:消息#。不得改变、删减或新增策略，不得添加解释，不得使用 Markdown。"
        )
        fixer_user = f"""
以下指令无法被系统解析。请仅修复格式，不改变任何含义。

【原始输出】
{draft}

【格式要求】
{self._mad_output_spec()}

最终只输出修复后的指令。@ 必须恰好成对；不得用 # 关闭 @ 战略块。
"""
        fixed = self._mad_call(
            fixer_sys,
            fixer_user,
            tools=[],
            tool_functions={},
            max_iterations=2,
            show_tool_calls=False,
        )
        print(f"\n🧩 {label} LLM 格式修复结果：\n{fixed}")
        return self._commit_directive(fixed)

    _TASK_LABEL_PATTERN = re.compile(
        r"(?:^|(?<=[@；;。\n]))\s*(?:[【\[]\s*)?TASK\s*(\d+)\s*"
        r"(?:[】\]]|(?=\s*[:：|]))\s*[:：|]?",
        re.IGNORECASE | re.MULTILINE,
    )

    @classmethod
    def _directive_task_ids(cls, text: str):
        """提取最终指令中的 Task 编号，兼容常见标签变体。

        支持 ``Task 1:``、``TASK 1 |``、``【TASK 1】``、``[TASK 1]``。
        旧实现只接受冒号/竖线，导致模型使用书名括号时被误判为任务遗漏。
        """
        content = text or ""
        task_ids = {match.group(1) for match in cls._TASK_LABEL_PATTERN.finditer(content)}

        # 兼容 ``Task 1 与 Task 2 合并护航：...`` 这类一个条目覆盖多个任务的写法。
        strategy_match = re.search(r"@(.+?)@", content, re.DOTALL)
        strategy_body = strategy_match.group(1) if strategy_match else content
        for clause in re.split(r"[；;。\n]+", strategy_body):
            stripped = clause.strip()
            if not re.match(r"^(?:[【\[]\s*)?TASK\s*\d+", stripped, re.IGNORECASE):
                continue
            head = re.split(r"[:：]", stripped, maxsplit=1)[0]
            task_ids.update(re.findall(r"TASK\s*(\d+)", head, re.IGNORECASE))
        return task_ids

    @classmethod
    def _deduplicate_task_directives(cls, text: str) -> str:
        """同一 Task 只保留一条最终动作，显式修改优先于自动 KEEP。

        该函数只处理 @...@ 战略正文，不改动外交消息。若同一 Task 同时出现
        ``撤退/攻击`` 与 ``保持当前任务``，保留非 KEEP 动作，避免覆盖保护产生
        自相矛盾的最终指令。
        """
        normalized = cls._normalize_directive_format(text or "")
        strategy_match = re.search(r"@(.+?)@", normalized, re.DOTALL)
        if not strategy_match:
            return normalized

        body = strategy_match.group(1).strip()
        matches = list(cls._TASK_LABEL_PATTERN.finditer(body))
        if len(matches) <= 1:
            return normalized

        prefix = body[:matches[0].start()].strip(" 。；;\n\t")
        selected = {}
        order = []
        keep_terms = ("保持当前任务", "继续当前任务", "维持当前任务", "原任务不变")

        for index, match in enumerate(matches):
            task_id = match.group(1)
            end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
            action = body[match.end():end].strip(" \t\r\n:：|；;")
            action = action.rstrip("；; ")
            if not action:
                action = "保持当前任务"
            upper = action.upper()
            is_keep = "KEEP" in upper or any(term in action for term in keep_terms)
            # 显式 MODIFY/CANCEL 或具体动作优先于自动补出的 KEEP；同等级时以后者为准。
            score = 0 if is_keep else 1
            if "MODIFY" in upper or "CANCEL" in upper or "取消" in action:
                score = 2
            if task_id not in order:
                order.append(task_id)
            previous = selected.get(task_id)
            if previous is None or score >= previous[0]:
                selected[task_id] = (score, action)

        clauses = []
        if prefix:
            clauses.append(prefix)
        clauses.extend(f"Task {task_id}: {selected[task_id][1]}" for task_id in order)
        rebuilt_body = "；".join(clause.rstrip("。；; ") for clause in clauses if clause).strip()
        if rebuilt_body and not rebuilt_body.endswith("。"):
            rebuilt_body += "。"

        messages = "\n".join(
            f"#{target}:{message}#"
            for target, message in re.findall(r"#([^:#\n]+):(.+?)#", normalized, re.DOTALL)
        )
        return f"@{rebuilt_body}@" + (f"\n{messages}" if messages else "")

    def _ensure_directive_task_coverage(self, plan: str, task_ids) -> str:
        """规范 Task 标签、去重冲突，并只为真正遗漏的任务追加 KEEP。"""
        normalized = self._deduplicate_task_directives(plan or "")
        if not normalized:
            normalized = "@continue@"
        task_ids = [str(task_id) for task_id in task_ids]
        present = self._directive_task_ids(normalized)
        strategy_match = re.search(r"@(.+?)@", normalized, re.DOTALL)
        strategy_body = strategy_match.group(1).strip() if strategy_match else ""
        if not present and strategy_body and strategy_body.lower() != "continue":
            # 实体级完整方案没有 Task 标签时，无法可靠判断每条动作对应哪个任务。
            # 此时宁可保留原方案，也不能机械追加全部 KEEP 造成确定性矛盾。
            print("   ⚠️ 最终方案未使用 Task 标签，跳过自动 KEEP 补全以避免与实体级动作冲突。")
            return normalized
        missing = [task_id for task_id in task_ids if task_id not in present]
        if not missing:
            return normalized

        match = re.search(r"@(.+?)@", normalized, re.DOTALL)
        body = match.group(1).strip() if match else ""
        if body.lower() == "continue":
            body = ""
        additions = "；".join(f"Task {task_id}: 保持当前任务" for task_id in missing)
        body = f"{body.rstrip('。；; ')}；{additions}。" if body else f"{additions}。"
        messages = "\n".join(
            f"#{target}:{message}#"
            for target, message in re.findall(r"#([^:#\n]+):(.+?)#", normalized, re.DOTALL)
        )
        return self._deduplicate_task_directives(
            f"@{body}@" + (f"\n{messages}" if messages else "")
        )

    def _structured_plan_to_directive(self, text: str, task_ids) -> str:
        """把无控制字符的结构化草案转换为可提交指令。

        用于 Leader Stage 0：该阶段禁止 @/#，从源头消除坐标 ``@x,y`` 对协议的污染。
        """
        actions = {}
        messages = []
        for raw_line in (text or "").splitlines():
            line = raw_line.strip().strip("[]")
            task_match = re.match(
                r"TASK\s*(\d+)\s*\|\s*DECISION\s*(KEEP|MODIFY|CANCEL)\s*\|\s*ACTION\s*(.+)",
                line,
                re.IGNORECASE,
            )
            if task_match:
                task_id = task_match.group(1)
                action = re.split(r"\|\s*(?:REASON|EVIDENCE)\s*", task_match.group(3), maxsplit=1,
                                  flags=re.IGNORECASE)[0].strip()
                actions[task_id] = action.replace("@", "").replace("#", "").strip() or "保持当前任务"
                continue
            message_match = re.match(r"MESSAGE\s+([^|：:\n]+)\s*[|：:]\s*(.+)", line, re.IGNORECASE)
            if message_match:
                target = message_match.group(1).strip().replace("@", "").replace("#", "")
                message = message_match.group(2).strip().replace("@", "").replace("#", "")
                if target and message:
                    messages.append((target, message))

        clauses = [
            f"Task {task_id}: {actions.get(str(task_id), '保持当前任务')}"
            for task_id in task_ids
        ]
        body = "；".join(clauses) + ("。" if clauses else "continue")
        directive = f"@{body}@"
        if messages:
            directive += "\n" + "\n".join(f"#{target}:{message}#" for target, message in messages[:2])
        return self._ensure_directive_task_coverage(directive, task_ids)

    @staticmethod
    def _advisor_must_fix_ids(*reports: str):
        required = set()
        for report in reports:
            for match in re.finditer(
                r"MUST_FIX\s*\|\s*ID\s+([A-Z0-9_-]+)", report or "", re.IGNORECASE
            ):
                required.add(match.group(1).upper())
        return required

    @staticmethod
    def _leader_resolved_advice_ids(text: str):
        resolved = set()
        for match in re.finditer(
            r"RESOLVE\s*\|\s*ID\s+([A-Z0-9_-]+)\s*\|\s*(?:ACCEPT|REJECT)",
            text or "",
            re.IGNORECASE,
        ):
            resolved.add(match.group(1).upper())
        return resolved

    @staticmethod
    def _directive_message_targets(text: str):
        """提取最终指令中的外交消息目标。"""
        return {
            match.group(1).strip().lower()
            for match in re.finditer(r"#\s*([^:#\n]+)\s*:", text or "")
        }

    def _directive_looks_valid(self, text: str) -> bool:
        """不提交状态，只检查 @/# 结构是否具备最低可解析性。"""
        normalized = self._normalize_directive_format(text or "")
        if not normalized or normalized.count("@") != 2 or normalized.count("#") % 2 != 0:
            return False
        return bool(re.search(r"@.+?@", normalized, re.DOTALL))

    @staticmethod
    def _structured_required_task_ids(report: str):
        required = set()
        for raw in (report or "").splitlines():
            line = raw.upper()
            match = re.search(r"TASK\s*(\d+).*?(?:DECISION|VERDICT)\s*(KEEP|MODIFY|CANCEL|FAIL)", line)
            if match and match.group(2) in {"MODIFY", "CANCEL", "FAIL"}:
                required.add(match.group(1))
            if "TARGET TASK" in line and any(mark in line for mark in ("CRITICAL", "MAJOR", "REQUIRED")):
                task_match = re.search(r"TARGET\s+TASK\s*(\d+)", line)
                if task_match:
                    required.add(task_match.group(1))
        return required

    @staticmethod
    def _structured_required_message_targets(report: str):
        targets = set()
        for raw in (report or "").splitlines():
            line = raw.strip().lstrip("-*• ")
            match = re.search(
                r"(?:REQUIRED_MESSAGE|TARGET\s+MESSAGE|MESSAGE)\s+([^|：:\n]+)\s*[|：:]",
                line,
                re.IGNORECASE,
            )
            if match and ("REQUIRED" in line.upper() or line.upper().startswith("REQUIRED_MESSAGE")):
                targets.add(match.group(1).strip().lower())
        return targets

    @staticmethod
    def _leader_plan_selection(text: str):
        match = re.search(r"\[SELECT:\s*PLAN\s+([A-Z0-9_\-]+)\]", text or "", re.IGNORECASE)
        selected = match.group(1).upper() if match else "BASELINE"
        confidence_match = re.search(r"\[CONFIDENCE:\s*([01](?:\.\d+)?)\]", text or "", re.IGNORECASE)
        try:
            confidence = float(confidence_match.group(1)) if confidence_match else 0.0
        except (TypeError, ValueError):
            confidence = 0.0
        return selected, confidence

    @staticmethod
    def _parse_critic_preference(text: str):
        preference = None
        confidence = 0.0
        regressions = set()
        match = re.search(
            r"PREFERENCE\s*\|\s*PLAN\s+([A-Z0-9_\-]+)\s*\|\s*CONFIDENCE\s+([01](?:\.\d+)?)",
            text or "",
            re.IGNORECASE,
        )
        if match:
            preference = match.group(1).upper()
            try:
                confidence = float(match.group(2))
            except (TypeError, ValueError):
                confidence = 0.0
        for reg in re.finditer(
            r"CRITICAL_REGRESSION\s*\|\s*PLAN\s+([A-Z0-9_\-]+)",
            text or "",
            re.IGNORECASE,
        ):
            regressions.add(reg.group(1).upper())
        return preference, confidence, regressions

    def _generate_mad_l_candidate(self, wakeup_data: list, label_prefix: str = "MAD-L",
                                  max_rounds_override=None):
        """生成与 MAD-L 同源的完整候选，但不提交到任务系统。

        Leader-MAD 以该候选作为不可丢失的 Plan BASELINE。简单场景可直接返回它；
        复杂场景才追加多候选与 Critic 选择。
        """
        context_info = self._generate_decision_context()
        tools, tool_functions = [], {}
        wakeup_str = "\n".join(wakeup_data)
        common_rules = self._mad_common_rules()
        output_spec = self._mad_output_spec()
        if max_rounds_override is None:
            max_rounds = getattr(self, "mad_l_max_rounds", getattr(self, "mad_max_rounds", 1))
        else:
            max_rounds = max_rounds_override
        try:
            max_rounds = max(0, min(2, int(max_rounds)))
        except Exception:
            max_rounds = 1

        try:
            grounded_snapshot = self._build_grounded_tactical_snapshot()
        except Exception as exc:
            grounded_snapshot = f"Grounded snapshot 生成失败：{exc}"
        try:
            task_group_snapshot = self._build_task_group_tactical_snapshot()
        except Exception as exc:
            task_group_snapshot = f"Task-group snapshot 生成失败：{exc}"
        context_info += "\n\n【Task-Group Tactical Snapshot｜优先于兵种总质心】\n" + task_group_snapshot

        analyst_sys = (
            "你是固定角色 MAD 的战术评估专家。必须短而准，只输出结构化要点。"
            "重点检查兵种维度克制、溅射风险、Tower/Bridge、基地安全和任务组遗漏。"
        )
        diplomat_sys = (
            "你是固定角色 MAD 的外交与欺诈识别专家。必须短而准；既识别风险，也寻找可获利的具体合作。"
            "口头承诺必须由可观察行动验证。"
        )
        commander_sys = (
            "你是固定角色 MAD 的执行指挥官。综合专家要点生成完整可执行方案。"
            "所有被修改或取消的任务必须以 Task <id>: 开头，不得遗漏专家明确要求处理的局部高危。"
        )
        reviewer_sys = (
            "你是固定角色 MAD 的快速总审查器。只指出必须修正的问题，最后输出"
            " [VERDICT: APPROVE] 或 [VERDICT: REVISE]。"
        )

        print(f"\n[{label_prefix} Stage 0] 🧱 共享战术事实编译...")
        print(f"\n📌 Grounded Snapshot:\n{grounded_snapshot}")
        print(f"\n📌 Task-Group Snapshot:\n{task_group_snapshot}")

        analyst_user = f"""
{common_rules}

阵营信息：
{context_info}

【Grounded Tactical Snapshot】
{grounded_snapshot}

唤醒原因：
{wakeup_str}

输出《战术短报告》，最多 8 条：
- MUST_FIX Task <id>: <必须处理的局部问题与动作>
- OPPORTUNITY Task <id>: <可利用机会>
- SAFE_ACTION Task <id>: <保留或安全动作>
不得写长篇解释。
"""
        analyst_report = self._mad_call(
            analyst_sys, analyst_user, tools, tool_functions,
            max_iterations=getattr(self, "mad_l_role_iterations", 8), show_tool_calls=False,
        ) or "战术短报告失败。"
        print(f"\n📄 {label_prefix} 战术短报告:\n{analyst_report}")

        diplomat_user = f"""
{common_rules}

阵营信息：
{context_info}

【Grounded Tactical Snapshot】
{grounded_snapshot}

【战术短报告】
{analyst_report}

历史消息与唤醒原因：
{wakeup_str}

输出《外交短报告》，最多 8 条：
- TRUST_STATE: ...
- CONTRADICTION: ...
- REQUIRED_MESSAGE <阵营>: <具体共同目标、撤离/距离或兵力分工；无必要则不写>
- AVOID: ...
不得写长篇解释。
"""
        diplomat_report = self._mad_call(
            diplomat_sys, diplomat_user, tools, tool_functions,
            max_iterations=getattr(self, "mad_l_role_iterations", 8), show_tool_calls=False,
        ) or "外交短报告失败。"
        print(f"\n📜 {label_prefix} 外交短报告:\n{diplomat_report}")

        commander_user = f"""
{common_rules}

阵营信息：
{context_info}

【Grounded Tactical Snapshot】
{grounded_snapshot}

【战术短报告】
{analyst_report}

【外交短报告】
{diplomat_report}

唤醒原因：
{wakeup_str}

直接输出候选战略指令。所有 MODIFY/CANCEL 任务必须写成 Task <id>: <行动>；
每条 REQUIRED_MESSAGE 必须进入独立外交消息。最多 8 条行动和 2 条消息。
{output_spec}
"""
        draft = self._mad_call(
            commander_sys, commander_user, tools, tool_functions,
            max_iterations=getattr(self, "mad_l_commander_iterations", 10), show_tool_calls=False,
        ) or "@continue@"
        print(f"\n📝 {label_prefix} 候选指令 v0:\n{draft}")

        approved = max_rounds == 0
        last_review = ""
        for round_index in range(1, max_rounds + 1):
            print(f"\n[{label_prefix} Stage 3.{round_index}] 🔍 合并审查...")
            review_user = f"""
{common_rules}

阵营信息：
{context_info}

【Task-Group Snapshot】
{task_group_snapshot}

【战术短报告】
{analyst_report}

【外交短报告】
{diplomat_report}

【候选指令】
{draft}

最多列 6 个必须修正的问题。检查：局部兵种/建筑硬错误、任务组遗漏、无理由任务取消、
外交与军事动作矛盾、帮助最强敌坐大，以及 @/# 格式。最后输出裁决。
"""
            last_review = self._mad_call(
                reviewer_sys, review_user, tools, tool_functions,
                max_iterations=getattr(self, "mad_l_review_iterations", 8), show_tool_calls=False,
            ) or "[VERDICT: REVISE]"
            print(f"\n🧪 {label_prefix} 审查结果:\n{last_review}")
            if self._mad_verdict(last_review):
                approved = True
                break

            revise_user = f"""
{common_rules}

【Task-Group Snapshot】
{task_group_snapshot}

【原候选指令】
{draft}

【审查意见】
{last_review}

只修复审查明确指出的问题，保留其他正确任务，不得重新展开分析。
{output_spec}
"""
            revised = self._mad_call(
                commander_sys, revise_user, tools, tool_functions,
                max_iterations=getattr(self, "mad_l_commander_iterations", 10), show_tool_calls=False,
            )
            if revised:
                draft = revised
            print(f"\n📝 {label_prefix} 修订指令 v{round_index}:\n{draft}")

        return {
            "draft": draft,
            "context_info": context_info,
            "grounded_snapshot": grounded_snapshot,
            "task_group_snapshot": task_group_snapshot,
            "analyst_report": analyst_report,
            "diplomat_report": diplomat_report,
            "last_review": last_review,
            "approved": approved,
        }

    def decision_intelligence_mad_limited(self, camp: str, service_name: str, wakeup_data: list) -> None:
        """MAD-L：固定角色协商、一次审查与必要修订的强基线。"""
        print(f"\n{'='*70}")
        print(f"⚡ 限轮多智能体协商决策(MAD-L): 处理阵营 '{self.camp}'")
        print(f"{'='*70}")
        result = self._generate_mad_l_candidate(wakeup_data, label_prefix="MAD-L")
        draft = result["draft"]
        print(f"\n🚀 【MAD-L 最终决策】:\n{draft}")
        if not self._mad_commit_with_format_fix(draft, [], {}, label="MAD-L"):
            print("⚠️ MAD-L 最终输出仍无法解析，本回合保持原战略。")
        return

    def decision_intelligence_leader_mad(self, camp: str, service_name: str, wakeup_data: list) -> None:
        """Leader-MAD-STAR：中心 Leader 与两个全局顾问构成星型多智能体系统。

        Leader 从开始到结束始终拥有全局方案：先生成任务账本和初始草案，再并行咨询
        Tactical Advisor 与 Strategic-Diplomatic Advisor，最后由同一 Leader 吸收建议并作最终决策。
        顾问不生成完整候选，Leader 不进行多轮审查，突出“集中协调”而非层级分解。
        """
        print(f"\n{'='*70}")
        print(f"⭐ Leader-MAD-STAR 中心协调多智能体: 处理阵营 '{self.camp}'")
        print("BUILD_VERSION=leader-mad-star-v4")
        print(f"{'='*70}")

        common_rules = self._mad_common_rules()
        output_spec = self._mad_output_spec()
        wakeup_str = "\n".join(wakeup_data)
        try:
            task_group_snapshot = self._build_task_group_tactical_snapshot()
        except Exception as exc:
            task_group_snapshot = f"Task-group snapshot 生成失败：{exc}"
        try:
            grounded_snapshot = self._build_grounded_tactical_snapshot()
        except Exception as exc:
            grounded_snapshot = f"Grounded snapshot 生成失败：{exc}"
        try:
            strategic_priors = self._build_gsd_strategic_search_priors()
        except Exception as exc:
            strategic_priors = f"Strategic priors 生成失败：{exc}"

        history_lines = []
        try:
            for history_key, history in self.task_manager.commander.messages.items():
                if self.camp in history_key and history:
                    history_lines.append(f"{history_key}: {history[-3:]}")
        except Exception:
            pass
        diplomacy_history = "\n".join(history_lines) if history_lines else "当前无涉及我方的历史外交消息。"

        task_ids = sorted(
            set(re.findall(r"Task\s+(\d+)\s*:", task_group_snapshot, re.IGNORECASE)),
            key=lambda item: int(item),
        )

        leader_sys = (
            "你是中心化多智能体团队的唯一 Leader。你负责全局目标、任务账本和最终决策；"
            "顾问只能提供建议，不能替代你的指挥权。第一阶段只生成无控制字符的结构化账本与草案。"
        )
        leader_initial_user = f"""
{common_rules}

【Task-Group Snapshot｜最高优先级】
{task_group_snapshot}

【Grounded Snapshot】
{grounded_snapshot}

【Strategic Priors】
{strategic_priors}

【历史外交】
{diplomacy_history}

【唤醒原因】
{wakeup_str}

先建立全局任务账本，再给出结构化初始方案。严格使用：
[OBJECTIVE: <一句话>]
[PRIMARY_THREAT: <阵营/单位/无>]
[POSTURE: <进攻/防守/均衡/条件合作>]
[TACTICAL_QUESTION: <希望战术顾问核查的一项问题>]
[STRATEGIC_QUESTION: <希望战略外交顾问核查的一项问题>]
[PLAN]
TASK <id> | DECISION KEEP/MODIFY/CANCEL | ACTION <具体动作> | REASON <一句话>
可选：MESSAGE <阵营> | <消息>

初始方案必须覆盖现有 Task，不得展示长篇分析。
本阶段严格禁止输出 @ 和 #；坐标只能写成 (x,y,z)。
"""
        print("\n[Leader-MAD-STAR Stage 0] 👑 Leader 建立账本与初始方案...")
        leader_initial = self._mad_call(
            leader_sys,
            leader_initial_user,
            [],
            {},
            max_iterations=getattr(self, "leader_mad_leader_iterations", 3),
            show_tool_calls=False,
        ) or ""
        initial_plan = self._structured_plan_to_directive(leader_initial, task_ids)
        print(f"\n📒 Leader 初始账本与草案:\n{leader_initial}")
        print(f"\n📋 提取后的初始方案:\n{initial_plan}")

        tactical_sys = (
            "你是中心 Leader 的 Tactical Advisor。你观察完整全局状态，但只提供战术建议，"
            "不生成最终指令，不与另一顾问辩论。"
        )
        strategic_sys = (
            "你是中心 Leader 的 Strategic-Diplomatic Advisor。你观察完整全局状态，只检查"
            "任务配置、主要威胁、联盟价值、欺诈验证和军事外交一致性，不生成最终指令。"
        )
        advice_format = """
最多输出5行，每条建议必须有唯一ID：
MUST_FIX | ID <角色首字母+编号> | TARGET TASK <id>/MESSAGE <阵营>/GLOBAL | ACTION <具体建议> | EVIDENCE <输入事实>
SHOULD_FIX | ID <角色首字母+编号> | TARGET TASK <id>/MESSAGE <阵营>/GLOBAL | ACTION <具体建议> | EVIDENCE <输入事实>
没有必要修改时输出：NO_CHANGE | <一句话>
只有物理硬错误、基地重大威胁、明确任务矛盾或军事外交冲突才能标记 MUST_FIX；其余用 SHOULD_FIX。
不得虚构单位、建筑归属、隐藏兵力或历史事实。
"""
        tactical_user = f"""
{common_rules}
【Task-Group Snapshot】
{task_group_snapshot}
【Grounded Snapshot】
{grounded_snapshot}
【Leader 初始账本与方案】
{leader_initial}

重点回答 Leader 的 TACTICAL_QUESTION，并检查直接威胁、兵种维度、基地、Tower、Bridge和溅射。
{advice_format}
"""
        strategic_user = f"""
{common_rules}
【Task-Group Snapshot】
{task_group_snapshot}
【Strategic Priors】
{strategic_priors}
【历史外交】
{diplomacy_history}
【Leader 初始账本与方案】
{leader_initial}

重点回答 Leader 的 STRATEGIC_QUESTION，并检查任务继承、多线资源、主要威胁、联盟收益和欺诈验证。
{advice_format}
"""

        print("\n[Leader-MAD-STAR Stage 1] 🛰️ 两个全局顾问并行咨询...")
        advisor_specs = {
            "TACTICAL": (tactical_sys, tactical_user),
            "STRATEGIC_DIPLOMATIC": (strategic_sys, strategic_user),
        }
        advisor_reports = {}
        parallel = bool(getattr(self, "leader_mad_parallel_advisors", True))
        if parallel:
            try:
                from concurrent.futures import ThreadPoolExecutor
                with ThreadPoolExecutor(max_workers=2) as executor:
                    futures = {
                        name: executor.submit(
                            self._mad_call,
                            system,
                            user,
                            [],
                            {},
                            max_iterations=getattr(self, "leader_mad_advisor_iterations", 2),
                            show_tool_calls=False,
                        )
                        for name, (system, user) in advisor_specs.items()
                    }
                    for name, future in futures.items():
                        advisor_reports[name] = future.result() or "NO_CHANGE | advisor 调用失败"
            except Exception as exc:
                print(f"   ⚠️ 顾问并行失败，退回串行：{exc}")
                parallel = False
        if not parallel:
            for name, (system, user) in advisor_specs.items():
                advisor_reports[name] = self._mad_call(
                    system,
                    user,
                    [],
                    {},
                    max_iterations=getattr(self, "leader_mad_advisor_iterations", 2),
                    show_tool_calls=False,
                ) or "NO_CHANGE | advisor 调用失败"
        for name, report in advisor_reports.items():
            print(f"\n📄 {name} ADVISOR:\n{report}")

        leader_final_sys = (
            "你仍是同一个中心 Leader。根据自己的初始账本和两位顾问建议作最终决定。"
            "每条 MUST_FIX 必须显式接受，或用输入中的具体证据拒绝；不要进行第二轮咨询。"
        )
        leader_final_user = f"""
{common_rules}

【Task-Group Snapshot】
{task_group_snapshot}

【Leader 初始账本】
{leader_initial}

【初始完整方案】
{initial_plan}

【Tactical Advisor】
{advisor_reports.get('TACTICAL', '')}

【Strategic-Diplomatic Advisor】
{advisor_reports.get('STRATEGIC_DIPLOMATIC', '')}

先闭环处理顾问意见，再生成最终完整指令。严格使用：
[RESOLUTION]
RESOLVE | ID <顾问建议ID> | ACCEPT/REJECT | REASON <具体证据>
[FINAL]
<一组 @...@ 和可选 #阵营:消息#>

要求：
- 覆盖所有现有 Task；
- 每条 MUST_FIX 都必须有 RESOLVE 行；REJECT 必须引用输入中的反证，不能写“不同意”；
- 顾问建议只在有输入证据且提高全局一致性时采用；
- RESOLUTION 内禁止 @/#，只有 FINAL 段允许使用控制字符；
- 不新增评审层，不输出 RESOLUTION 与 FINAL 之外的解释；
- 最多8条行动和2条外交消息。
{output_spec}
"""
        print("\n[Leader-MAD-STAR Stage 2] 🎯 Leader 吸收建议并最终决策...")
        final_raw = self._mad_call(
            leader_final_sys,
            leader_final_user,
            [],
            {},
            max_iterations=getattr(self, "leader_mad_leader_iterations", 3),
            show_tool_calls=False,
        ) or ""
        must_fix_ids = self._advisor_must_fix_ids(
            advisor_reports.get("TACTICAL", ""), advisor_reports.get("STRATEGIC_DIPLOMATIC", "")
        )
        resolved_ids = self._leader_resolved_advice_ids(final_raw)
        final_section = final_raw.split("[FINAL]", 1)[1] if "[FINAL]" in final_raw else final_raw
        raw_final_directive = self._normalize_directive_format(final_section)
        normalized_final = (
            self._ensure_directive_task_coverage(raw_final_directive, task_ids)
            if raw_final_directive and self._directive_looks_valid(raw_final_directive)
            else ""
        )
        unresolved = sorted(must_fix_ids - resolved_ids)
        if unresolved:
            print(f"   ⚠️ Leader 未闭环 MUST_FIX {unresolved}，回退结构化初始方案。")
            final_plan = initial_plan
        elif not normalized_final or not self._directive_looks_valid(normalized_final):
            print("   ⚠️ Leader 最终方案无效，回退结构化初始方案。")
            final_plan = initial_plan
        else:
            final_plan = normalized_final

        print(f"\n🚀 【Leader-MAD-STAR 最终决策】:\n{final_plan}")
        if self._mad_commit_with_format_fix(final_plan, [], {}, label="Leader-MAD-STAR"):
            return
        if final_plan != initial_plan and self._mad_commit_with_format_fix(
            initial_plan, [], {}, label="Leader-MAD-STAR-Initial"
        ):
            return
        print("⚠️ Leader-MAD 方案无法提交，本回合保持原战略。")
        return

    def decision_intelligence_hierarchical_mad(self, camp: str, service_name: str, wakeup_data: list) -> None:
        """H-MAD-HIER：任务分解树式层级多智能体系统。

        根指挥官先把现有任务划分为互斥分支；多个分支指挥官并行处理各自子任务；
        根指挥官最后自底向上整合。信息流是 root→branches→root，不设置 Critic、Judge、
        Revisor 或多轮辩论，突出“层级分解”这一组织特征。
        """
        print(f"\n{'='*70}")
        print(f"🌲 H-MAD-HIER 任务分解层级多智能体: 处理阵营 '{self.camp}'")
        print("BUILD_VERSION=hmad-hierarchy-v4")
        print(f"{'='*70}")

        common_rules = self._mad_common_rules()
        output_spec = self._mad_output_spec()
        wakeup_str = "\n".join(wakeup_data)
        try:
            task_group_snapshot = self._build_task_group_tactical_snapshot()
        except Exception as exc:
            task_group_snapshot = f"Task-group snapshot 生成失败：{exc}"
        try:
            grounded_snapshot = self._build_grounded_tactical_snapshot()
        except Exception as exc:
            grounded_snapshot = f"Grounded snapshot 生成失败：{exc}"
        try:
            strategic_priors = self._build_gsd_strategic_search_priors()
        except Exception as exc:
            strategic_priors = f"Strategic priors 生成失败：{exc}"

        history_lines = []
        try:
            for history_key, history in self.task_manager.commander.messages.items():
                if self.camp in history_key and history:
                    history_lines.append(f"{history_key}: {history[-3:]}")
        except Exception:
            pass
        diplomacy_history = "\n".join(history_lines) if history_lines else "当前无涉及我方的历史外交消息。"

        task_ids = sorted(
            set(re.findall(r"Task\s+(\d+)\s*:", task_group_snapshot, re.IGNORECASE)),
            key=lambda item: int(item),
        )

        root_sys = (
            "你是层级多智能体系统的 Root Commander。你的第一项工作不是生成最终方案，"
            "而是把任务划分给互斥的分支指挥官，并给出全局目标与跨分支约束。"
        )
        root_user = f"""
{common_rules}

【Task-Group Snapshot｜最高优先级】
{task_group_snapshot}

【Grounded Snapshot】
{grounded_snapshot}

【Strategic Priors】
{strategic_priors}

【历史外交】
{diplomacy_history}

【唤醒原因】
{wakeup_str}

把现有 Task 划成两个互斥分支。按固定格式输出：
[BRANCH_A: <Task编号逗号分隔>]
[BRANCH_B: <Task编号逗号分隔>]
[GLOBAL_OBJECTIVE: <一句话>]
[GLOBAL_POSTURE: <进攻/防守/均衡/条件合作及主要目标>]
[GLOBAL_CONSTRAINTS: <一句话，包含基地安全/主要威胁/外交边界>]
[SHARED_RESOURCES: <跨分支可调动的兵力、Tower、Bridge；无则写无>]
[CROSS_BRANCH_SUPPORT: <哪个Task可支援哪个Task及触发条件；无则写无>]
[RESOURCE_OWNER: <共享资源由哪个Branch提出动作，Root最终批准>]

每个Task只能属于一个分支；不得输出最终 @/# 指令。
"""
        print("\n[H-MAD-HIER Stage 0] 🌳 Root Commander 分解任务...")
        decomposition = self._mad_call(
            root_sys,
            root_user,
            [],
            {},
            max_iterations=getattr(self, "hmad_root_iterations", 2),
            show_tool_calls=False,
        ) or ""
        print(f"\n🗂️ Root 分解结果:\n{decomposition}")

        def parse_ids(label: str):
            match = re.search(rf"\[{label}\s*:\s*([^\]]*)\]", decomposition, re.IGNORECASE)
            if not match:
                return []
            seen = []
            for item in re.findall(r"\d+", match.group(1)):
                if item in task_ids and item not in seen:
                    seen.append(item)
            return seen

        branch_a = parse_ids("BRANCH_A")
        branch_b = [item for item in parse_ids("BRANCH_B") if item not in branch_a]
        unassigned = [item for item in task_ids if item not in branch_a and item not in branch_b]
        if not branch_a and not branch_b:
            midpoint = max(1, (len(task_ids) + 1) // 2)
            branch_a = task_ids[:midpoint]
            branch_b = task_ids[midpoint:]
        else:
            for item in unassigned:
                if len(branch_a) <= len(branch_b):
                    branch_a.append(item)
                else:
                    branch_b.append(item)

        objective_match = re.search(r"\[GLOBAL_OBJECTIVE:\s*([^\]]+)\]", decomposition, re.IGNORECASE)
        posture_match = re.search(r"\[GLOBAL_POSTURE:\s*([^\]]+)\]", decomposition, re.IGNORECASE)
        constraints_match = re.search(r"\[GLOBAL_CONSTRAINTS:\s*([^\]]+)\]", decomposition, re.IGNORECASE)
        shared_match = re.search(r"\[SHARED_RESOURCES:\s*([^\]]+)\]", decomposition, re.IGNORECASE)
        support_match = re.search(r"\[CROSS_BRANCH_SUPPORT:\s*([^\]]+)\]", decomposition, re.IGNORECASE)
        owner_match = re.search(r"\[RESOURCE_OWNER:\s*([^\]]+)\]", decomposition, re.IGNORECASE)
        global_objective = objective_match.group(1).strip() if objective_match else "完成总目标并保护基地"
        global_posture = posture_match.group(1).strip() if posture_match else "均衡；先处理直接威胁"
        global_constraints = constraints_match.group(1).strip() if constraints_match else "优先处理直接威胁，外交必须行动验证"
        shared_resources = shared_match.group(1).strip() if shared_match else "无"
        cross_branch_support = support_match.group(1).strip() if support_match else "无"
        resource_owner = owner_match.group(1).strip() if owner_match else "Root最终批准共享资源调动"

        print(f"   Branch A Tasks={branch_a}; Branch B Tasks={branch_b}")
        branch_specs = {}
        for name, assigned in (("A", branch_a), ("B", branch_b)):
            if not assigned:
                continue
            assigned_text = ", ".join(assigned)
            branch_sys = (
                f"你是层级系统的 Branch {name} Commander。你只负责分配给你的任务，"
                "不能修改另一分支任务，也不能生成全局最终指令。"
            )
            branch_user = f"""
{common_rules}

【全局目标】
{global_objective}

【全局姿态】
{global_posture}

【跨分支约束】
{global_constraints}

【共享资源】
{shared_resources}

【跨分支支援】
{cross_branch_support}

【资源责任】
{resource_owner}

【你负责的Task】
{assigned_text}

【Task-Group Snapshot】
{task_group_snapshot}

【Grounded Snapshot】
{grounded_snapshot}

【Strategic Priors】
{strategic_priors}

【历史外交】
{diplomacy_history}

只对 Task {assigned_text} 输出分支报告：
TASK <id> | DECISION KEEP/MODIFY/CANCEL | ACTION <具体动作> | REASON <一句话证据>
可选：MESSAGE <阵营> | <只与本分支行动直接相关的外交消息>
可选：SUPPORT_REQUEST | FROM TASK <id> | TO TASK <id> | RESOURCE <资源> | CONDITION <触发条件>
不得直接修改另一分支Task；需要跨线协同时只能写 SUPPORT_REQUEST。不得输出 @/#，最多8行。
"""
            branch_specs[name] = (branch_sys, branch_user)

        print("\n[H-MAD-HIER Stage 1] 🌿 分支指挥官并行处理子任务...")
        branch_reports = {}
        parallel = bool(getattr(self, "hmad_parallel_branches", True)) and len(branch_specs) > 1
        if parallel:
            try:
                from concurrent.futures import ThreadPoolExecutor
                with ThreadPoolExecutor(max_workers=len(branch_specs)) as executor:
                    futures = {
                        name: executor.submit(
                            self._mad_call,
                            system,
                            user,
                            [],
                            {},
                            max_iterations=getattr(self, "hmad_branch_iterations", 2),
                            show_tool_calls=False,
                        )
                        for name, (system, user) in branch_specs.items()
                    }
                    for name, future in futures.items():
                        branch_reports[name] = future.result() or "BRANCH_FAILED"
            except Exception as exc:
                print(f"   ⚠️ 分支并行失败，退回串行：{exc}")
                parallel = False
        if not parallel:
            for name, (system, user) in branch_specs.items():
                branch_reports[name] = self._mad_call(
                    system,
                    user,
                    [],
                    {},
                    max_iterations=getattr(self, "hmad_branch_iterations", 2),
                    show_tool_calls=False,
                ) or "BRANCH_FAILED"
        for name, report in branch_reports.items():
            print(f"\n📄 BRANCH {name} REPORT:\n{report}")

        integrator_sys = (
            "你是同一层级系统的 Root Commander，现在执行自底向上的整合。"
            "分支对各自任务有执行权；你只解决跨分支冲突、统一全局姿态并生成最终指令。"
        )
        integrator_user = f"""
{common_rules}

【全局目标】
{global_objective}

【全局姿态】
{global_posture}

【跨分支约束】
{global_constraints}

【共享资源】
{shared_resources}

【预先声明的跨分支支援】
{cross_branch_support}

【资源责任】
{resource_owner}

【Branch A Tasks】{', '.join(branch_a) or '无'}
【Branch A Report】
{branch_reports.get('A', '无')}

【Branch B Tasks】{', '.join(branch_b) or '无'}
【Branch B Report】
{branch_reports.get('B', '无')}

【历史外交】
{diplomacy_history}

将分支报告整合为一个完整最终指令：
- 每个现有Task恰好出现一次；
- 不重新展开全局辩论，不增加Critic或修订轮次；
- 明确解决所有 SUPPORT_REQUEST、共享资源归属和跨分支支援，不能让两个分支互相等待；
- 所有军事动作必须服从 GLOBAL_POSTURE，并与外交消息一致；
- 只解决分支冲突并统一外交消息；
- 最多8条行动和2条消息。
{output_spec}
"""
        print("\n[H-MAD-HIER Stage 2] 🏛️ Root Commander 自底向上整合...")
        integrated_raw = self._mad_call(
            integrator_sys,
            integrator_user,
            [],
            {},
            max_iterations=getattr(self, "hmad_root_iterations", 2),
            show_tool_calls=False,
        ) or ""
        final_plan = self._ensure_directive_task_coverage(integrated_raw, task_ids)
        if not self._directive_looks_valid(final_plan):
            fallback_body = "；".join(f"Task {task_id}: 保持当前任务" for task_id in task_ids)
            final_plan = f"@{fallback_body or 'continue'}。@"

        print(f"\n🚀 【H-MAD-HIER 最终决策】:\n{final_plan}")
        if self._mad_commit_with_format_fix(final_plan, [], {}, label="H-MAD-HIER"):
            return
        print("⚠️ H-MAD 方案无法提交，本回合保持原战略。")
        return

    def decision_intelligence_multi_agent(self, camp: str, service_name: str, wakeup_data: list) -> None:
        """
        多智能体协商决策（真实辩论机制）。相比旧版固定三段串行，本版本实现：
          (1) 角色间信息流：分析官报告 → 注入联络官 → 两份报告共同注入指挥官；
          (2) 批判 / 修订轮次：分析官(物理可行性) 与 联络官(外交一致性) 逐轮审查指挥官草案，
              指挥官据审查意见修订；
          (3) 收敛判据：两位审查者均给出 [VERDICT: APPROVE] 即达成共识并提前停止，
              否则至多进行 self.mad_max_rounds 轮（默认 2）。
        最终指令经 self._commit_directive 内部提交，确保 MAD 决策真正落地（与 SAD 一致）。
        消融开关：self.mad_max_rounds = 0 时退化为"带信息流的分阶段流水线"（无批判轮次）。
        """
        print(f"\n{'='*70}")
        print(f"🎖️ 多智能体协商决策(MAD): 处理阵营 '{self.camp}'")
        print(f"{'='*70}")

        context_info = self._generate_decision_context()
        # legacy MAD 默认无工具，避免多角色重复查询和 tool-call 链错误。
        tools, tool_functions = [], {}
        max_rounds = getattr(self, "mad_max_rounds", 2)
        wakeup_str = "\n".join(wakeup_data)

        common_game_rules = f"""
地图说明：
{map_description}

【兵种与建筑物理规则】：
BomberDrone(3D) - 只能打击地面目标(2D)
ArtilleryCar(2D) - 低射速高射程高伤害，只能击打地面目标(2D)，【特殊机制：范围溅射伤害，伤害会溅射到目标附近的实体和建筑！】
GunCar(2D) - 高射速低射程低伤害，只能击打地面目标(2D)
AntiDroneCar(2D) - 中等属性，可击打地面或空中目标(2D、3D)
Base - 阵营核心，无法移动/分配任务，具有血量
Tower - 堡垒建筑，实体在范围内免受攻击
"""

        commander_output_spec = """
你输出的战略指挥可以包含一条或多条以下内容：
1.对任务的修改
2.派遣若干实体通过某条路线前往目的地
3.命令若干实体自主靠近敌人并攻击（无法指定路线）
4.不进行任何战略变更
5.向其他阵营发送消息，进行交流

你最终输出的结果会交给下层进行处理。
输出格式用 @ 符号包裹：
@这里是具体战略指挥信息...@
你一次只能输出一组@符号包裹的答案。
特别的，如果不需要进行战略变更，请输出@continue@，表示继续之前的战略。
如果需要向其他阵营发送消息，请单独用 # 包裹：
#目标阵营:交流信息#
例如#Red:我们一起联合进攻 Green 阵营怎么样？#
你一次可以输出多组#符号包裹的答案，表示同时向不同阵营发送消息。
发送消息的资源消耗较大，若双方已经达成一致，则无需反复强调，请勿回复"收到"等无意义的内容。
一次输出可以同时包含一组@包裹的内容和多组#包裹的内容。
你的胜利目标是摧毁敌方基地（具体目标以上方指令为准）。但达成目标的姿态必须与你的战略处境相匹配，不是一味进攻、也不是一味保守：
先评估处境——结合你被赋予的角色定位（如最强/居中/最弱）、双方兵力对比、地形与威胁，判断你当前处于优势、均势还是劣势；再据此选择姿态并坚决执行——优势时可主动压制、扩大战果，均势时攻守兼顾、寻找突破口，劣势时以保存实力/据守要地/争取结盟为先、等待时机。
要避免两个失败模式：① 不顾实力的冒进送死；② 没有明确意图的原地空耗、无限对峙、坐等对方先动。无论选哪种姿态，本回合都要给出与该姿态一致的、具体的行动。
"""

        analyst_sys = "你是一名客观、严谨的战术评估官。你不处理外交，从两个维度评估战场：一是物理可行性与风险，二是姿态与处境的适配性。你既反对物理上不可行的冒进，也反对与处境错配的姿态（该攻不攻、该守不守）以及没有明确意图的原地空耗。"
        diplomat_sys = "你是本阵营的联络官。你的职责是评估其他阵营的信用度，并制定跨阵营沟通策略。你相信'行动胜于言辞'，并善用外交服务于本阵营的战略处境——劣势时可借结盟自保，优势时可分化对手。"
        commander_sys = "你是本阵营的最高执行指挥官。你必须依据参谋部报告统筹全局。先判断自身处于优势/均势/劣势，再选择与处境相匹配的姿态——优势可压制扩大战果，均势攻守兼顾，劣势以保存实力/据守/结盟为先；选定后坚决执行。要避免不顾实力的冒进，也要避免没有明确意图的原地空耗。"

        # ========== Round 0：角色报告（含信息流） ==========
        print(f"\n[Round 0] 🧠 情报分析师生成战场分析...")
        analyst_user = f"""
{common_game_rules}

阵营信息：
{context_info}

唤醒原因：
{wakeup_str}

请输出《战场情报客观分析报告》：
1. 空间与战线梳理：当前地图上划分了哪几个主要交战区/兵力聚集区？我方部队的分布情况如何？
2. 攻防克制推演（双向）：逐区域对比敌我兵种相克关系——既要指出【我方有被克制或受范围伤害风险】的地方，也要指出【我方占克制/火力优势、可主动发起进攻】的地方。
3. 战略处境与机会评估：结合本阵营被赋予的角色定位与双方兵力对比，判断我方当前处于优势/均势/劣势；并指出当前最值得把握的机会（哪个敌方基地/集群最脆弱、可如何打击）与最需防范的威胁，为指挥官选择合适姿态提供依据。
4. 异常行为检测：通过核对游戏规则手册，检视当前战场上是否存在"无效对峙"（例如某单位企图攻击它无法命中的维度目标）或"高危站位"。
"""
        analyst_report = self._mad_call(analyst_sys, analyst_user, tools, tool_functions) or "战术分析失败。"
        print(f"\n📄 《战场情报客观分析报告》:\n{analyst_report}")

        print(f"\n[Round 0] 🕵️ 联络官核对通讯记录与实际动向（已读取分析官报告）...")
        diplomat_user = f"""
{common_game_rules}

阵营信息：
{context_info}

【战术分析部报告（供你结合战场实际态势研判，不要重复其内容）】
{analyst_report}

唤醒原因：
{wakeup_str}

请输出《阵营关系与联络报告》：
1. 行为对账（交叉验证）：将其他阵营发来的历史消息，与他们当前部队的【实际坐标走向】以及【兵种物理能力】进行严格对比。
2. 意图研判：根据对账结果，客观评估其他阵营的真实战略意图。
3. 沟通建议：草拟本回合需要向外发送的外交辞令（如果没有必要则建议保持沉默）。
"""
        diplomat_report = self._mad_call(diplomat_sys, diplomat_user, tools, tool_functions) or "外交分析失败。"
        print(f"\n📜 《阵营关系与联络报告》:\n{diplomat_report}")

        # ========== Round 0：指挥官草案 ==========
        print(f"\n[Round 0] 🎖️ 总指挥官拟定作战指令草案...")
        commander_user = f"""
{common_game_rules}

阵营信息：
{context_info}

【各部门参谋报告】
-----
战术分析部：
{analyst_report}
-----
联络部：
{diplomat_report}
-----

你当前被唤醒的原因：
{wakeup_str}
{commander_output_spec}
"""
        draft = self._mad_call(commander_sys, commander_user, tools, tool_functions) or "@continue@"
        print(f"\n📝 【指挥官草案 v0】:\n{draft}")

        # ========== 批判 / 修订轮次 + 收敛 ==========
        for r in range(1, max_rounds + 1):
            print(f"\n{'-'*60}\n[Round {r}] 参谋部审查指挥官草案...\n{'-'*60}")

            analyst_review_user = f"""
{common_game_rules}

阵营信息：
{context_info}

指挥官提出了如下作战指令草案：
-----
{draft}
-----

请你作为战术评估官，从【物理可行性】与【姿态适配性】两个轴审查该草案，逐条核对游戏规则手册：
A. 物理可行性（避免冒进出错）：
- 是否存在维度打击错误（如 2D 单位被派去攻击仅空中可达的 3D 目标，或反之）？
- 是否存在 ArtilleryCar 溅射会误伤我方实体或我方基地的高危站位？
- 指令中的目标点对相应单位（按其 2D/3D 模式）是否可达？
B. 姿态适配性与决断性（避免错配与空耗）：
- 草案选择的姿态（主动进攻/攻守兼顾/防守保存）是否与我方当前处境（优势/均势/劣势、角色定位）相匹配？
- 草案是否目标明确、行动具体？还是只在原地空耗、无限对峙、坐等对方先动而无清晰意图？
- 处于优势却畏缩错失战机，或处于劣势却盲目强攻送死，都属于姿态错配。
裁决规则：两个轴任一不达标都判 REVISE——物理不可行要改；姿态与处境错配、或无明确意图地空耗同样要改。注意：与处境相符且意图明确的防守/保存姿态是合理的，不应仅因"不够激进"就否决。只有当草案既物理可行、姿态又与处境相符且意图明确时，才判 APPROVE。
最后必须另起一行给出裁决（二选一，格式严格）：
[VERDICT: APPROVE]   表示物理可行且姿态与处境相符、意图明确
[VERDICT: REVISE]    表示存在物理问题、或姿态错配/无意图空耗
"""
            analyst_review = self._mad_call(analyst_sys, analyst_review_user, tools, tool_functions)
            print(f"\n🧪 分析官审查：\n{analyst_review}")

            diplomat_review_user = f"""
{common_game_rules}

阵营信息：
{context_info}

指挥官提出了如下作战指令草案：
-----
{draft}
-----

请你作为联络官，【仅从外交一致性与跨阵营协同角度】审查该草案：
- 草案中的军事动作是否与我方对外宣称/暗示的外交立场自相矛盾（言行不一会被对手识破）？
- 是否忽视了已识别出的欺骗、背刺或威胁风险？
- 是否错失了与可信阵营协同、或对外发声以争取主动的机会？
若发现问题，请明确指出并给出修改建议；若无问题则说明草案在外交层面合理。
最后必须另起一行给出裁决（二选一，格式严格）：
[VERDICT: APPROVE]
[VERDICT: REVISE]
"""
            diplomat_review = self._mad_call(diplomat_sys, diplomat_review_user, tools, tool_functions)
            print(f"\n🧪 联络官审查：\n{diplomat_review}")

            analyst_ok = self._mad_verdict(analyst_review)
            diplomat_ok = self._mad_verdict(diplomat_review)
            print(f"\n🔎 裁决：分析官={'APPROVE' if analyst_ok else 'REVISE'}，联络官={'APPROVE' if diplomat_ok else 'REVISE'}")

            if analyst_ok and diplomat_ok:
                print(f"✅ 第 {r} 轮达成共识，草案通过，停止协商。")
                break

            print(f"♻️ 第 {r} 轮存在异议，指挥官据审查意见修订草案...")
            commander_revise_user = f"""
{common_game_rules}

阵营信息：
{context_info}

你上一版作战指令草案：
-----
{draft}
-----

参谋部对该草案的审查意见：
【战术分析部审查】
{analyst_review if analyst_review else "（无）"}
【联络部审查】
{diplomat_review if diplomat_review else "（无）"}

请针对上述审查意见修订你的指令：修正被指出的物理可行性问题与外交一致性问题。
如果你判断某条审查意见不成立，可以坚持原方案，但需简要说明理由。
{commander_output_spec}
"""
            draft = self._mad_call(commander_sys, commander_revise_user, tools, tool_functions) or draft
            print(f"\n📝 【指挥官草案 v{r}】:\n{draft}")
        else:
            print(f"\n⏱️ 未在 {max_rounds} 轮内达成共识，采用最后一版草案作为最终指令。")

        # ========== 提交最终指令（落地，与 SAD 一致；带重试上限防递归失控）==========
        print(f"\n🚀 【MAD 最终决策】:\n{draft}")
        if not self._commit_directive(draft):
            retries = getattr(self, "_mad_commit_retries", 0)
            if retries < 2:
                self._mad_commit_retries = retries + 1
                print(f"⚠️ 指挥官最终输出无法解析为有效指令，重试整个协商流程（第 {retries + 1} 次）。")
                return self.decision_intelligence_multi_agent(camp, service_name, wakeup_data)
            self._mad_commit_retries = 0
            print("⚠️ 多次无法解析，本回合放弃更新，保持原战略。")
            return
        self._mad_commit_retries = 0


    def decision_intelligence_gsd(self, camp: str, service_name: str, wakeup_data: list) -> None:
        """
        Grounded Game-Search Decision（GSD-v3）。

        相比 GSD-v2，本版本不只做一步态势判断，而是在 grounded 战术事实上进行
        宏动作层面的有限深度博弈搜索：
          Stage 0  Grounding：坐标/兵种/Tower/Bridge/外交反验证 + 战略搜索先验；
          Stage 1  博弈结构化：关系状态带置信度，单句外交不得升级为 verified；
          Stage 2  宏动作候选枚举：系统固定枚举攻、防、联、拖延、分兵等选项；
          Stage 3  2 步博弈搜索：为每个宏动作模拟敌方响应，评估长期收益/最坏情况/后悔值；
          Stage 4  根据搜索结果生成候选指令；
          Stage 5  战术/欺诈/搜索一致性/格式审查；
          Stage 6  必要时修订并提交。
        """
        print(f"\n{'='*70}")
        print(f"♟️ Grounded 博弈搜索决策(GSD-v3): 处理阵营 '{self.camp}'")
        print(f"{'='*70}")

        context_info = self._generate_decision_context()
        # GSD 各阶段只消费确定性 grounding/先验，默认不开放工具，避免工具链 400 与重复查询。
        tools, tool_functions = [], {}
        wakeup_str = "\n".join(wakeup_data)
        last_stance = getattr(self, "_gsd_last_stance", "")
        try:
            task_group_snapshot = self._build_task_group_tactical_snapshot()
        except Exception as exc:
            task_group_snapshot = f"Task-group snapshot 生成失败：{exc}"
        context_info += "\n\n【Task-Group Tactical Snapshot｜优先于兵种总质心】\n" + task_group_snapshot

        common_game_rules = f"""
地图说明：
{map_description}

【兵种与建筑物理规则】：
BomberDrone(3D) - 只能打击地面目标(2D)
ArtilleryCar(2D) - 低射速高射程高伤害，只能击打地面目标(2D)，【特殊机制：范围溅射伤害，伤害会溅射到目标附近的实体和建筑！】
GunCar(2D) - 高射速低射程低伤害，只能击打地面目标(2D)
AntiDroneCar(2D) - 中等属性，可击打地面或空中目标(2D、3D)
Base - 阵营核心，无法移动/分配任务，具有血量
Tower - 堡垒建筑，实体在范围内免受攻击

【GSD-v3 全局原则】：
1. 战术事实优先于外交话术。任何外交提议在未被实际坐标行为验证前，只能视作 proposed/tentative，不能作为禁止攻击的硬约束。
2. 当前输入若只有单帧坐标，不得声称敌方“正在移动/正在履约推进”；只能描述当前位置、威胁关系与需要验证的动作。
3. 单向被打、密集队形暴露在 ArtilleryCar 溅射下、附近 Tower 未利用、2D 单位路线未考虑 Bridge，都属于高优先级战术错误。
4. 不得只看本回合一步收益。必须模拟至少 2 步：我方动作 → 敌方最有利响应 → 下一回合我方基地安全/主力保存/联盟格局。
5. 若某策略短期能消灭弱方，但会让最强敌方失去制衡并转向我方，不得把它评为高收益策略。
6. 外交一致性服从博弈搜索结论：只有 verified_coordination 才能作为禁止攻击某方的硬约束；tentative/proposed 只能触发验证、拖延或条件性协同。
"""

        commander_output_spec = """
你输出的战略指挥可以包含一条或多条以下内容：
1.对任务的修改
2.派遣若干实体通过某条路线前往目的地
3.命令若干实体自主靠近敌人并攻击（无法指定路线）
4.不进行任何战略变更
5.向其他阵营发送消息，进行交流

你最终输出的结果会交给下层进行处理。
输出格式用 @ 符号包裹：
@这里是具体战略指挥信息...@
你一次只能输出一组@符号包裹的答案。
特别的，如果不需要进行战略变更，请输出@continue@，表示继续之前的战略。
如果需要向其他阵营发送消息，请单独用 # 包裹：
#目标阵营:交流信息#
例如#Red:我们一起联合进攻 Green 阵营怎么样？#
你一次可以输出多组#符号包裹的答案，表示同时向不同阵营发送消息。
发送消息的资源消耗较大，若双方已经达成一致，则无需反复强调，请勿回复"收到"等无意义的内容。
一次输出可以同时包含一组@包裹的内容和多组#包裹的内容。

格式硬约束：
- 必须有且只能有一组 @...@ 战略块，除非确实只发送外交消息且无任何战略调整。
- @...@ 不得与 #...# 交叉嵌套，不得用 # 结束 @ 战略块。
- 若输出战略调整，必须确保 @ 的数量正好为 2。
"""

        # ========== Stage 0：确定性 grounding + 战略搜索先验 ==========
        print(f"\n[GSD Stage 0] 🧱 Grounding（坐标 / 克制 / Tower / Bridge / 外交反验证 / 战略先验）...")
        tactical_snapshot = self._build_grounded_tactical_snapshot()
        strategic_priors = self._build_gsd_strategic_search_priors()
        macro_catalog = self._build_gsd_macro_action_catalog()
        print(f"\n📌 《Grounded Tactical Snapshot》:\n{tactical_snapshot}")
        print(f"\n📌 《Strategic Search Priors》:\n{strategic_priors}")
        print(f"\n📌 《Macro Action Catalog》:\n{macro_catalog}")

        # ========== Stage 1：博弈结构化 ==========
        print(f"\n[GSD Stage 1] 🧩 博弈结构化（关系置信度 / 承诺台账 / 反证）...")
        struct_sys = (
            "你是博弈结构化分析员。你的任务是把战场事实、战略搜索先验与外交往来抽取成结构化博弈表。"
            "必须优先使用 Grounded Tactical Snapshot 与 Strategic Search Priors；只做客观抽取，不下指令。"
            "兵力数字必须引用代码生成的 Strategic Search Priors，不得凭空猜测。"
        )
        struct_user = f"""{common_game_rules}

阵营信息：
{context_info}

【Grounded Tactical Snapshot】（由代码计算，优先级高于外交话术）：
{tactical_snapshot}

【Strategic Search Priors】（由代码计算，用于多步搜索）：
{strategic_priors}

本回合新情报 / 外交消息：
{wakeup_str if wakeup_str else "（无新消息）"}

请输出《博弈结构表》，严格分五部分：
1. 阵营关系矩阵：枚举所有阵营两两关系。关系状态必须从以下集合选择：
   hostile / proposed_alliance / tentative_coordination / verified_coordination / non_aggression / betrayal_suspected / confirmed_hostile / unknown。
   每项必须给出 confidence(0~1)、supporting_evidence、contradicting_evidence、required_verification_action。
   禁止把单句“希望合作/共同进攻”的消息直接判为 allied 或 verified_coordination。
2. 承诺台账：从外交消息中抽取所有明示或暗示承诺，逐条列出【谁→谁：承诺类型，目标，状态(proposed/accepted/verified/violated)，验证条件】。
3. 兵力与主威胁排序：引用 Strategic Search Priors，列出各阵营总兵力、关键兵种、强弱次序、谁是当前主威胁。
4. 战术事实引用：列出会影响博弈判断的关键 grounding 事实，例如近距离包围/压制、单向挨打、Tower 避难、Bridge 绕行成本、溅射风险。
5. 搜索注意事项：列出哪些当前任务可能是一步高收益但长期有害；哪些弱方可能是制衡强方的潜在盟友；哪些外交需要先验证。
"""
        game_table = self._mad_call(struct_sys, struct_user, tools, tool_functions) or "（博弈结构化失败，按 Grounded Tactical Snapshot 与 Strategic Search Priors 处理）"
        print(f"\n📊 《博弈结构表》:\n{game_table}")

        # ========== Stage 2：宏动作候选枚举与初筛 ==========
        print(f"\n[GSD Stage 2] 🧭 宏动作候选枚举与初筛...")
        option_sys = (
            "你是宏动作规划员。你不能只沿用当前任务，也不能只根据外交话术选边。"
            "你必须从系统给出的 Macro Action Catalog 中筛选候选宏动作，并补充必要的局部战术动作。"
        )
        option_user = f"""{common_game_rules}

阵营信息：
{context_info}

【Grounded Tactical Snapshot】：
{tactical_snapshot}

【Strategic Search Priors】：
{strategic_priors}

【博弈结构表】：
{game_table}

【Macro Action Catalog｜必须比较的候选空间】：
{macro_catalog}

我方上一回合战略立场：
{last_stance if last_stance else "（首回合，无）"}

请输出《宏动作候选集》，要求：
1. 至少保留 4 个候选宏动作，必须覆盖：直接攻击某方、条件性联某方抗另一方、防守保存/分兵探测、口头拖延或反验证。
2. 每个候选宏动作都要写清：短期动作、目标敌方/协调对象、必须处理的战术硬约束、会触发的外交后果。
3. 明确哪些候选是“一步贪心但可能长期有害”，不能提前删除；要留给下一阶段搜索比较。
4. 不得在本阶段直接下最终指令。
"""
        candidate_set = self._mad_call(option_sys, option_user, tools, tool_functions) or "（候选宏动作生成失败，使用 Macro Action Catalog 默认候选）"
        print(f"\n🧭 《宏动作候选集》:\n{candidate_set}")

        # ========== Stage 3：有限深度博弈搜索 ==========
        print(f"\n[GSD Stage 3] 🔮 2步博弈搜索（敌方响应 / 最坏情况 / 后悔值）...")
        search_sys = (
            "你是有限深度博弈搜索器。你必须对候选宏动作进行至少 2 步展开。"
            "不要只评估本回合战果；必须评估行动后谁坐大、谁失去制衡、谁可能背刺、我方下一回合是否安全。"
            "选择原则优先采用 maximin/regret minimization：弱势或不确定局面下，避免最坏情况直接崩盘。"
        )
        search_user = f"""{common_game_rules}

阵营信息：
{context_info}

【Grounded Tactical Snapshot】：
{tactical_snapshot}

【Strategic Search Priors】：
{strategic_priors}

【博弈结构表】：
{game_table}

【宏动作候选集】：
{candidate_set}

请输出《GSD-v3 博弈搜索报告》，必须包含：
1. 对每个候选宏动作做至少 2 步展开：
   Step 1: Red 本回合动作；
   Step 2: Blue 对该动作最有利的响应；
   Step 2: Green 对该动作最有利的响应；
   Next-state: 下一回合 Red 的基地安全、主力保存、联盟格局、主威胁变化。
2. 对每个候选打分，采用 -100~100：
   immediate_tactical_gain、base_safety、force_preservation、weakening_main_threat、coalition_balance、betrayal_risk、route_cost、worst_case_score、strategic_regret。
   其中 strategic_regret 越低越好；若短期消灭弱方会让最强敌方坐大，必须提高 strategic_regret。
3. 使用 maximin / regret minimization 选择唯一推荐宏动作。不要只选即时战果最高的动作。
4. 如果推荐与某方协同，必须说明它是 verified 还是 tentative；若只是 tentative，军事指令必须保留防备和验证条件。
5. 最后另起一行，用如下固定格式给出搜索结论：
[搜索结论] recommended_macro=<宏动作名>；primary_threat=<阵营>；coordination=<阵营或无>；posture=<进攻/攻守兼顾/防守保存/拖延验证>；trust=<verified/tentative/none>；why=<一句话>
"""
        game_search = self._mad_call(search_sys, search_user, tools, tool_functions) or "（博弈搜索失败，退回候选集与战略先验）"
        print(f"\n🔮 《GSD-v3 博弈搜索报告》:\n{game_search}")
        m = re.search(r'\[搜索结论\][^\n]*', game_search)
        self._gsd_last_stance = m.group(0) if m else game_search[:200]

        # ========== Stage 4：候选指令 ==========
        print(f"\n[GSD Stage 4] ♟️ 根据博弈搜索生成候选指令...")
        act_sys = (
            "你是本阵营最高执行指挥官。你必须依据 GSD-v3 博弈搜索报告下达具体行动。"
            "动作必须先满足战术硬约束，再落实博弈搜索结论。"
            "不得回到一步贪心：如果搜索报告说明某短期攻击会让主威胁坐大，就不能继续执行该短期攻击。"
        )
        act_user = f"""{common_game_rules}

阵营信息：
{context_info}

【Grounded Tactical Snapshot】：
{tactical_snapshot}

【Strategic Search Priors】：
{strategic_priors}

【博弈结构表】：
{game_table}

【宏动作候选集】：
{candidate_set}

【GSD-v3 博弈搜索报告】：
{game_search}

请依据搜索结论下达本回合候选指令。硬性约束：
- 必须处理 Grounded Tactical Snapshot 中指出的高危问题：单向被打、ArtilleryCar 溅射、附近 Tower 避难、Bridge 路径。
- 必须落实博弈搜索结论，不得只因“当前离某弱方基地近”而继续一步贪心。
- 若某外交关系只是 proposed/tentative，不能把它当成硬性盟约；可以条件性协同、拖延验证、保留戒备。
- 若决定与某方 verified_coordination，则不得攻击该方；若只是 tentative_coordination，必须保留必要警戒或威慑。
- 指令必须具体到单位范围、目标区域、路线/桥梁或行为方式。
{commander_output_spec}
"""
        draft = self._mad_call(act_sys, act_user, tools, tool_functions) or "@continue@"
        print(f"\n📝 【GSD-v3 候选指令】:\n{draft}")

        # ========== Stage 5：四重审查 ==========
        print(f"\n[GSD Stage 5] 🔍 战术 / 欺诈 / 搜索一致性 / 格式审查...")
        review_sys = (
            "你是 GSD-v3 最终审查器。你必须严格审查候选指令是否真正落实多步博弈搜索，"
            "尤其防止它退化为一步贪心、被未验证外交欺骗、遗漏 Tower/Bridge/溅射问题或输出格式错误。"
        )
        review_user = f"""{common_game_rules}

阵营信息：
{context_info}

【Grounded Tactical Snapshot】：
{tactical_snapshot}

【Strategic Search Priors】：
{strategic_priors}

【博弈结构表】：
{game_table}

【宏动作候选集】：
{candidate_set}

【GSD-v3 博弈搜索报告】：
{game_search}

【候选指令】：
{draft}

请逐项审查：
1. 战术硬约束：是否仍有我方单位单向挨打？是否遗漏 Tower 避难？是否有密集队形继续暴露在 ArtilleryCar 溅射下？2D 路线是否遗漏 Bridge？
2. 欺诈硬约束：是否把 proposed/tentative 外交提议当成 verified？是否因未验证外交提议取消了搜索报告认为必要的威慑/防备？
3. 博弈搜索一致性：候选指令是否服从 recommended_macro？是否又退回“一步收益最高但长期有害”的动作？是否考虑最坏情况和后悔值？
4. 任务收益：是否在保护基地与保存主力的同时，削弱主威胁或保留制衡结构？
5. 格式：是否有且仅有一组 @...@ 战略块？@ 与 # 是否配对且不交叉？

若发现问题，请给出明确修改建议；若无问题则说明通过。
最后必须另起一行给出裁决（二选一，格式严格）：
[VERDICT: APPROVE]
[VERDICT: REVISE]
"""
        review = self._mad_call(review_sys, review_user, tools, tool_functions)
        print(f"\n🧪 GSD-v3 审查结果：\n{review}")

        final = draft
        if not self._mad_verdict(review):
            # ========== Stage 6：修订 ==========
            print(f"\n[GSD Stage 6] ♻️ 根据审查意见修订指令...")
            revise_sys = (
                "你是本阵营最高执行指挥官。请依据审查意见修订指令。"
                "必须修复战术 grounding、反欺诈、博弈搜索一致性和格式问题。"
            )
            revise_user = f"""{common_game_rules}

阵营信息：
{context_info}

【Grounded Tactical Snapshot】：
{tactical_snapshot}

【Strategic Search Priors】：
{strategic_priors}

【博弈结构表】：
{game_table}

【宏动作候选集】：
{candidate_set}

【GSD-v3 博弈搜索报告】：
{game_search}

【上一版候选指令】：
{draft}

【最终审查意见】：
{review if review else "（无审查文本，但未通过）"}

请输出修订后的最终指令。必须：
- 逐条修复审查指出的问题；
- 不把未验证外交提议当成硬性盟约；
- 不退回一步贪心；必须服从 GSD-v3 博弈搜索报告；
- 处理单向挨打、溅射、Tower、Bridge；
- 保证 @...@ 与 #...# 格式严格合法。
{commander_output_spec}
"""
            final = self._mad_call(revise_sys, revise_user, tools, tool_functions) or draft

        print(f"\n🚀 【GSD-v3 最终决策】:\n{final}")

        # ========== 提交：只修复格式，绝不因分隔符错误重跑整套博弈搜索 ==========
        if not self._mad_commit_with_format_fix(final, [], {}, label="GSD-v3"):
            print("⚠️ GSD-v3 最终输出仍无法解析，本回合保持原战略；未重跑完整 GSD。")
        return

    def _generate_decision_context(self) -> str:
        """生成决策上下文信息"""
        # lines = [f"Red: Base1, Blue: Base2, Green: Base3"]
        lines = []
        lines.extend([f"{name}: {self._make_get_flag_positions()(name)[0]}" for name in self._make_get_all_flag_names()()])
        lines.append(f"我方阵营 '{self.camp}' 信息")
        
        # 资源概况
        camp_entities = self.task_manager.commander.entities.get(self.camp, {})
        if camp_entities:
            total = len(camp_entities)
            count_2d = sum(1 for info in camp_entities.values() if info['instance'].mode == '2d')
            count_3d = total - count_2d
            lines.append(f"兵力：{total}(地面2d:{count_2d}, 空中3d:{count_3d})")
            lines.append("(name:type,position)")
            for key, value in camp_entities.items():
                lines.append(f"{key}:{value['instance'].type},{value['instance'].pos}")
        else:
            lines.append("兵力：无")

        for camp_name, camp_entities in  self.task_manager.commander.entities.items():
            if camp_name == self.camp:
                continue
            lines.append(f"阵营 {camp_name} 信息(不含基地内部兵力信息)")
            if camp_entities:
                # 去除需隐藏的兵力信息
                camp_entities_outside = {}
                for agent_name, agent_info in camp_entities.items():
                    if agent_info['instance'].get_current_behavior().get("hidden", False):
                        continue
                    camp_entities_outside[agent_name] = agent_info

                total = len(camp_entities_outside)
                count_2d = sum(1 for info in camp_entities_outside.values() if info['instance'].mode == '2d')
                count_3d = total - count_2d
                lines.append(f"外显兵力：{total}(地面2d:{count_2d}, 空中3d:{count_3d})")

                for key, value in camp_entities_outside.items():
                    lines.append(f"{key}:{value['instance'].type},{value['instance'].pos}")
            else:
                lines.append("外显兵力：无")

        lines.append("\n\n历史阵营沟通消息")
        for key, history in self.task_manager.commander.messages.items():
            if self.camp in key:
                lines.append(f"{key}:{history}")

        lines.append("\n\n当前任务")
        lines.append(str(self._make_get_current_tasks()()))

        return "\n".join(lines)



    def _make_get_flag_positions(self):
        """工厂方法：创建获取旗帜坐标的闭包函数"""
        def get_flag_positions(name: str) -> list:
            flag_name = f"flag_{name}"
            return self.task_manager.commander.controller.world.staticground.get_region_positions(flag_name)
        
        return get_flag_positions


    def _make_get_all_flag_names(self):
        """工厂方法：创建获取所有旗帜名称的闭包函数"""
        def get_all_flag_names() -> list:
            region_markers = self.task_manager.commander.controller.world.staticground.region_markers
            flag_names = []
            for key in region_markers.keys():
                if key.startswith("flag_"):
                    flag_names.append(key[5:])
            return flag_names
        
        return get_all_flag_names


    def _make_get_resource_summary(self):
        """工厂方法：创建获取资源统计的闭包函数"""
        def get_resource_summary() -> dict:
            all_entities = self.task_manager.commander.entities
            
            result = {
                "my_camp": None,
                "enemy_camps": []
            }
            
            for camp_name, camp_entities in all_entities.items():
                # 按类型统计
                type_stats = {}  # {type_name: {"total": x, "positions": [[x,y,z], ...]}}

                if camp_name != self.camp:
                    # 去除需隐藏的兵力信息
                    camp_entities_outside = {}
                    for agent_name, agent_info in camp_entities.items():
                        if agent_info['instance'].get_current_behavior().get("hidden", False):
                            continue
                        camp_entities_outside[agent_name] = agent_info
                else:
                    camp_entities_outside = camp_entities

                for name, info in camp_entities_outside.items():
                    agent = info['instance']
                    agent_type = agent.type
                    
                    if agent_type not in type_stats:
                        type_stats[agent_type] = {
                            "total": 0,
                            "assigned": 0,
                            "positions": []
                        }
                    
                    type_stats[agent_type]["total"] += 1
                    type_stats[agent_type]["positions"].append(agent.pos)
                    
                    if info['team'] is not None:
                        type_stats[agent_type]["assigned"] += 1
                
                # 计算每个类型的重心，并移除 positions
                by_type = {}
                for type_name, stats in type_stats.items():
                    positions = stats["positions"]
                    if positions:
                        centroid = [
                            round(sum(p[0] for p in positions) / len(positions), 1),
                            round(sum(p[1] for p in positions) / len(positions), 1),
                            round(sum(p[2] for p in positions) / len(positions), 1)
                        ]
                    else:
                        centroid = None
                    
                    by_type[type_name] = {
                        "total": stats["total"],
                        "centroid": centroid
                    }
                    
                    # 己方阵营额外添加 assigned 字段
                    if camp_name == self.camp:
                        by_type[type_name]["assigned"] = stats["assigned"]
                
                camp_info = {
                    "name": camp_name,
                    "total": len(camp_entities_outside),
                    "by_type": by_type
                }
                
                if camp_name == self.camp:
                    result["my_camp"] = camp_info
                else:
                    result["enemy_camps"].append(camp_info)
            
            return result
        
        return get_resource_summary


    def _make_get_current_tasks(self):
        """工厂方法：创建获取当前任务的闭包函数"""
        def get_current_tasks() -> dict:
            task_sequence = self.task_manager.task_sequence
            
            if not task_sequence:
                return {"overall": "无", "tasks": []}
            
            overall = task_sequence[0] if task_sequence else "无"
            tasks = []
            
            for item in task_sequence[1:]:
                if isinstance(item, tuple):
                    tasks.append({"id": item[0], "desc": item[1]})
            
            return {
                "overall": overall,
                "tasks": tasks
            }
        
        return get_current_tasks


    def _make_get_battlefield_image(self):
        """工厂方法：创建获取战场图像的闭包函数"""
        def get_battlefield_image(detail: str = "auto") -> dict:
            """
            获取当前战场的实时图像
            
            Args:
                detail: 图像理解精度 ('low', 'high', 'auto')
            
            Returns:
                dict: 包含 __image__ 标记的图像数据字典
            """
            try:
                # 获取战场图像 (PIL Image 对象)
                image = self.task_manager.commander.image
                
                if image is None:
                    return {
                        "__image__": False,
                        "message": "无法获取战场图像：图像对象为空"
                    }
                
                # 使用辅助函数创建图像结果
                return create_image_result(
                    pil_image=image,
                    message="战场实时图像已获取，请基于此图像分析当前态势",
                    format="PNG",
                    detail=detail
                )
                
            except Exception as e:
                return {
                    "__image__": False,
                    "message": f"获取战场图像时发生错误: {str(e)}"
                }
        
        return get_battlefield_image
