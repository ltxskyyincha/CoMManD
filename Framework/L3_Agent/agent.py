import random
from Framework.L2_PhysicalConstraints.physicalconstraints import PhysicalConstraints

class Agent:
    """
    代表一个存在于 PhysicalConstraints 世界中的动态实体。
    每个代理在创建时被赋予一个固定的移动模式 ('2d' or '3d')，
    并据此执行其所有移动和寻路行为。
    """
    def __init__(self, world: PhysicalConstraints, name: str, initial_pos: tuple, camp: str = None, 
                 mode: str = '3d', health: int = 3, attack_power: int = 1, controller = None):
        """
        初始化 Agent 实例，并设定其移动模式。

        :param world: PhysicalConstraints 类的实例，代理将存在于此世界中。
        :param name: 代理的唯一名称。
        :param initial_pos: 代理的初始三维坐标 (x, y, z)。
        :param mode: 代理的移动模式, '2d' (仅限z=0平面) 或 '3d'。默认为 '3d'。
        :param health: 代理的生命值，默认为 3。
        :param attack_power: 代理的攻击力，默认为 1。
        :raises ValueError: 如果登录失败、模式无效或位置不可用。
        """
        self.world = world
        self.name = name
        self.camp = camp
        self.controller = controller
        self._border_color = (0, 0, 0, 255)
        self._attacked_border_color = (255, 0, 0, 255)
        self._last_attacked_frame = -2
        
        if mode not in ['2d', '3d']:
            raise ValueError(f"无效的模式 '{mode}'。请使用 '2d' 或 '3d'。")
        self.mode = mode
        
        # 2D 模式下的 Z 坐标验证
        if self.mode == '2d' and initial_pos[2] != 0:
            raise ValueError(f"2D 代理 '{name}' 的初始位置 Z 坐标必须为 0，但提供了 {initial_pos}")

        self.is_logged_in = False

        # 战斗属性
        self.health = health
        self.attack_power = attack_power

        # 丢包模式: 'full' (完全执行), 'deadlock' (死锁丢包), 'random' (随机丢包)
        self._packet_loss_mode = 'full'
        self._packet_loss_prob = 0.0
        self._packet_loss_rng = random.Random()
        self._move_history = []  # 记录历史 delta，用于死锁检测

        # 使用底层 is_empty 检查初始位置
        # 底层会自动检查 blocks_for_{mode} 区域
        if not self.world.is_empty(initial_pos, mode=self.mode):
            raise ValueError(f"代理 '{name}' 的初始位置 {initial_pos} 不可用（障碍物或已被占用）")

        self.world.login(self.name, initial_pos)
        self.is_logged_in = True

    def __repr__(self):
        return self.name

    @property
    def border_color(self) -> tuple:
        """获取边框颜色，被攻击帧返回被攻击颜色"""
        if self.controller and self._last_attacked_frame + 1 == self.controller.current_frame:
            return self._attacked_border_color
        return self._border_color

    def set_packet_loss_mode(self, mode: str, probability: float = 0.5, seed: int = None):
        """
        设置丢包模式。

        :param mode: 'full' (完全执行), 'deadlock' (死锁丢包), 'random' (随机丢包)。
        :param probability: 丢包概率，仅在 'deadlock' 和 'random' 模式下生效，范围 [0.0, 1.0]。
        """
        if mode not in ('full', 'deadlock', 'random'):
            raise ValueError(f"无效的丢包模式 '{mode}'。请使用 'full', 'deadlock' 或 'random'。")
        if not (0.0 <= probability <= 1.0):
            raise ValueError(f"丢包概率必须在 [0.0, 1.0] 范围内，但提供了 {probability}")
        self._packet_loss_mode = mode
        self._packet_loss_prob = probability
        self._packet_loss_rng = random.Random(seed)
        self._move_history.clear()

    def _is_deadlocked(self, current_delta: tuple) -> bool:
        """
        检测是否进入死锁状态。
        条件: 前三次 delta + 当前 delta 共4个，全部非零，且每相邻两个 delta 之和为 (0,0,0)。
        即序列为 [d, -d, d, -d] 的往复振荡模式。

        :param current_delta: 当前的移动增量。
        :return: 是否处于死锁状态。
        """
        if len(self._move_history) < 3:
            return False

        # 取最近3次 + 当前，组成长度为4的序列
        sequence = self._move_history[-3:] + [current_delta]

        # 全部非零
        for d in sequence:
            if d == (0, 0, 0):
                return False

        # 每相邻两个 delta 之和为 (0, 0, 0)
        for i in range(len(sequence) - 1):
            d1, d2 = sequence[i], sequence[i + 1]
            if (d1[0] + d2[0], d1[1] + d2[1], d1[2] + d2[2]) != (0, 0, 0):
                return False

        return True

    def logout(self):
        """
        显式地将此代理从世界中登出。
        """
        if not self.is_logged_in:
            return
        self.world.logout(self.name)
        self.is_logged_in = False

    @property
    def pos(self) -> tuple:
        """
        一个只读属性，用于实时从世界中获取代理的当前位置。
        """
        if not self.is_logged_in:
            raise RuntimeError(f"Agent '{self.name}' 已登出，无法获取其位置。")
        try:
            return self.world.entity_by_name[self.name]
        except KeyError:
            self.is_logged_in = False
            raise RuntimeError(f"严重错误: Agent '{self.name}' 状态为已登录，但在世界中找不到！")

    def move(self, delta: tuple) -> tuple[bool, str]:
        """
        尝试移动代理。此方法会根据代理自身的模式强制执行移动约束。
        
        :param delta: 移动增量 (dx, dy, dz)，每个分量只能是 -1, 0, 或 1
        :return: (success, message) 元组
        """
        if not self.is_logged_in:
            raise RuntimeError(f"无法移动已登出的 Agent '{self.name}'。")
        
        # 2D 模式不能沿 Z 轴移动
        if self.mode == '2d' and delta[2] != 0:
            message = f"移动失败: '{self.name}' 是一个 '2d' 代理，不能沿 Z 轴移动。"
            return False, message
        
        # 计算目标位置
        current_pos = self.pos
        target_pos = (
            current_pos[0] + delta[0],
            current_pos[1] + delta[1],
            current_pos[2] + delta[2]
        )
        
        # 使用底层 is_empty 检查目标位置
        # 底层会自动检查 blocks_for_{mode} 区域
        if not self.world.is_empty(target_pos, mode=self.mode):
            message = f"移动失败: 目标位置 {target_pos} 不可用（障碍物、已被占用或区域限制）"
            return False, message
        
        # ---- 丢包判定 ----
        should_drop = False

        if self._packet_loss_mode == 'deadlock':
            if self._is_deadlocked(delta):
                should_drop = self._packet_loss_rng.random() < self._packet_loss_prob
            self._move_history.append(delta)

        elif self._packet_loss_mode == 'random':
            should_drop = self._packet_loss_rng.random() < self._packet_loss_prob

        # 'full' 模式: should_drop 保持 False

        if should_drop:
            message = f"移动丢包: '{self.name}' 的移动 {delta} 被丢弃（模式: {self._packet_loss_mode}，概率: {self._packet_loss_prob}）"
            return False, message

        # 执行移动
        success, message = self.world.move(self.name, delta)
            
        return success, message

    def attack(self, target: 'Agent') -> tuple[bool, int]:
        """
        攻击目标代理。
        
        :param target: 要攻击的 Agent 实例。
        :return: (success, remaining_health) 元组，success 始终为 True，remaining_health 为目标剩余生命值。
        """
        # TODO: 参数校验暂时跳过
        
        # 调用目标的被攻击方法
        remaining_health = target.be_attacked(self)
        
        return True, remaining_health, target.name

    def be_attacked(self, attacker: 'Agent') -> int:
        """
        被攻击时调用的方法。
        
        :param attacker: 攻击发起者的 Agent 实例。
        :return: 减扣血量后的剩余生命值。
        """
        # 记录被攻击的时间帧
        if self.controller:
            self._last_attacked_frame = self.controller.current_frame
        
        # 读取攻击者的攻击力
        damage = attacker.attack_power
        
        # 减扣生命值（最小为0）
        self.health = max(0, self.health - damage)
        
        return self.health

    def regional_behavior(self, region_name: str) -> dict:
        """
        根据区域名称返回该区域的特性字典。
        此方法可被子类覆盖以实现特定的区域行为逻辑。
        
        :param region_name: 区域标记的名称。
        :return: 该区域的特性字典。
        """
        # 与区域绑定的 speed_decay 会影响寻路结果，各区域之间需互斥
        # 若实体同时处在两个带有 speed_decay 参数的区域中，寻路时的cost_map在重叠区域中会随机取其中一个值，而非叠加

        if self.mode == "2d" and region_name == "sand":
            return {'speed_decay': 2}
        if region_name == "hidden":
            return {'hidden': True}
        if region_name.startswith("tower"):
            tower_number = region_name[5:]
            tower_health = self.controller.tower_health[int(tower_number)-1]
            if tower_health:
                return {'be_protected': tower_number}

        return {}

    def get_current_behavior(self) -> dict:
        """
        获取代理当前所在位置的行为特性字典。
        """
        return self.get_pos_behavior(self.pos)
    
    def get_pos_behavior(self, pos) -> dict:
        """
        获取代理在指定位置的行为特性字典。
        """
        # 这里是实体在某个位置的行为特效，它是包含区域特性与自身特性
        # 编译器会综合考虑这个方法的结果，而寻路时只会考虑区域特性，因为自身特性不会影响cost_map
        
        if not self.is_logged_in:
            raise RuntimeError(f"无法获取已登出的 Agent '{self.name}' 的行为特性。")
        
        regions = self.world.staticground.get_regions_at_position(pos)
        
        if not regions:
            return {}
        
        merged_behavior = {}
        for region_name in regions:
            region_behavior = self.regional_behavior(region_name)
            merged_behavior.update(region_behavior)
        
        return merged_behavior