"""
Combat Units - 四种攻击单元

1. BomberDrone - 炸弹无人机（3D），只能打击正下方z=0的点，直线遮挡检测（只检查障碍物）
2. ArtilleryCar - 火炮无人车（2D），高后摇高射程高伤害，抛物线攻击圆环范围，只检查障碍物遮挡
3. GunCar - 机枪无人车（2D），低后摇低射程低伤害，直线攻击
4. AntiDroneCar - 反无人机无人车（2D），中等属性，可打地面或空中目标

所有单元都有蓝量系统，蓝量耗尽则无法攻击。
遮挡规则：
- 炸弹无人机、火炮无人车：只检查障碍物遮挡，不检查实体遮挡
- 机枪无人车、反无人机无人车：
  - 前摇期间：只检查障碍物遮挡，遮挡则丢失目标
  - 攻击帧：检查障碍物遮挡 + 实体遮挡，第一个实体和目标同阵营才攻击
"""
import math
from Framework.L3_Agent.agent import Agent
from PIL import ImageDraw


class CombatUnit(Agent):
    """
    战斗单元基类，在 Agent 基础上增加蓝量系统。
    """
    
    def __init__(self, world, name: str, initial_pos: tuple, camp: str = None,
                 mode: str = '3d', health: int = 3, attack_power: int = 1,
                 controller=None, mana: int = 10, mana_cost: int = 1):
        """
        初始化战斗单元。
        
        :param mana: 初始蓝量（也是最大蓝量）
        :param mana_cost: 每次攻击消耗的蓝量
        """
        super().__init__(world, name, initial_pos, camp, mode, health, attack_power, controller)
        self.mana = mana
        self.max_mana = mana
        self.mana_cost = mana_cost
        
        # 特效相关
        self.current_target = None
        self.start_color = (0, 255, 0, 255)
        self.end_color = (255, 0, 0, 255)
    
    def can_attack(self) -> bool:
        """检查是否有足够蓝量进行攻击"""
        return self.mana >= self.mana_cost
    
    def consume_mana(self) -> bool:
        """
        消耗蓝量进行攻击。
        
        :return: True 表示消耗成功，False 表示蓝量不足
        """
        if not self.can_attack():
            return False
        self.mana -= self.mana_cost
        return True
    
    def restore_mana(self, amount: int):
        """恢复蓝量"""
        self.mana = min(self.max_mana, self.mana + amount)

    @staticmethod
    def get_pierced_voxels(p0: tuple, p1: tuple) -> list:
        """
        获取两点直线连线穿过的所有体素坐标。
        
        Args:
            p0 (tuple): 起点坐标 (x, y, z)
            p1 (tuple): 终点坐标 (x, y, z)
            
        Returns:
            list: 包含路径上所有方格坐标的列表 [(x,y,z), ...]
        """
        x, y, z = p0
        end_x, end_y, end_z = p1
        
        path = [(x, y, z)]
        
        if (x, y, z) == (end_x, end_y, end_z):
            return path

        dx = abs(end_x - x)
        dy = abs(end_y - y)
        dz = abs(end_z - z)
        
        step_x = 1 if end_x > x else -1
        step_y = 1 if end_y > y else -1
        step_z = 1 if end_z > z else -1
        
        inf = float('inf')
        t_delta_x = 1.0 / dx if dx != 0 else inf
        t_delta_y = 1.0 / dy if dy != 0 else inf
        t_delta_z = 1.0 / dz if dz != 0 else inf
        
        t_max_x = 0.5 * t_delta_x
        t_max_y = 0.5 * t_delta_y
        t_max_z = 0.5 * t_delta_z
        
        EPSILON = 1e-9

        while x != end_x or y != end_y or z != end_z:
            min_t = min(t_max_x, t_max_y, t_max_z)
            
            if t_max_x <= min_t + EPSILON:
                x += step_x
                t_max_x += t_delta_x
                
            if t_max_y <= min_t + EPSILON:
                y += step_y
                t_max_y += t_delta_y
                
            if t_max_z <= min_t + EPSILON:
                z += step_z
                t_max_z += t_delta_z
                
            path.append((x, y, z))
        
        return path

    def _is_same_camp(self, entity_name: str, target: 'Agent') -> bool:
        """判断指定实体是否和目标同阵营"""
        if self.controller is None:
            return False
        
        entity = self.controller.agents.get(entity_name)
        if entity is None:
            return False
        
        return entity.camp == target.camp

    def draw_attack_effect(self, image, cell_size: int, y_size: int):
        """
        在图像上绘制攻击特效（从自己到目标的渐变色射线）。
        """
        if self.current_target is None:
            return
        if hasattr(self.current_target, 'is_logged_in') and not self.current_target.is_logged_in:
            return
        
        try:
            if isinstance(self.current_target, tuple):
                target_pos = self.current_target
            else:
                target_pos = self.current_target.pos
            my_pos = self.pos
        except RuntimeError:
            return
        
        start_img_x = my_pos[0] * cell_size + cell_size // 2
        start_img_y = (y_size - 1 - my_pos[1]) * cell_size + cell_size // 2
        
        end_img_x = target_pos[0] * cell_size + cell_size // 2
        end_img_y = (y_size - 1 - target_pos[1]) * cell_size + cell_size // 2
        
        draw = ImageDraw.Draw(image)
        
        dx = end_img_x - start_img_x
        dy = end_img_y - start_img_y
        steps = max(abs(dx), abs(dy), 1)
        
        for i in range(steps):
            t = i / steps
            t_next = (i + 1) / steps
            
            x1 = int(start_img_x + dx * t)
            y1 = int(start_img_y + dy * t)
            x2 = int(start_img_x + dx * t_next)
            y2 = int(start_img_y + dy * t_next)
            
            r = int(self.start_color[0] + (self.end_color[0] - self.start_color[0]) * t)
            g = int(self.start_color[1] + (self.end_color[1] - self.start_color[1]) * t)
            b = int(self.start_color[2] + (self.end_color[2] - self.start_color[2]) * t)
            a = int(self.start_color[3] + (self.end_color[3] - self.start_color[3]) * t)
            
            draw.line([(x1, y1), (x2, y2)], fill=(r, g, b, a), width=2)

    def be_attacked(self, attacker: 'Agent') -> int:
        """
        被攻击时调用的方法。
        被攻击者在塔内，攻击者不在塔内时，被攻击者扣塔血
        
        :param attacker: 攻击发起者的 Agent 实例。
        :return: 减扣血量后的剩余生命值。
        """
        # 记录被攻击的时间帧
        if self.controller:
            self._last_attacked_frame = self.controller.current_frame
        
        # 读取攻击者的攻击力
        damage = attacker.attack_power
        
        # 减扣生命值（最小为0）
        be_protected = self.get_current_behavior().get("be_protected", False)
        if be_protected and not attacker.get_current_behavior().get("be_protected", False):
            # 被保护
            self.controller.tower_health[int(be_protected)-1] = max(0, self.controller.tower_health[int(be_protected)-1] - damage)
        else:
            self.health = max(0, self.health - damage)
        
        return self.health


    # draw_self 方法说明：
    # 子类可以重写此方法来自定义实体的绘制形状。
    # 如果子类没有定义此方法，上层绘制函数将使用默认的菱形(2d)或圆形(3d)。
    # 方法签名: draw_self(self, draw, cx, cy, radius, color, border_color)

class Base(Agent):

    def __init__(self, world, name: str, initial_pos: tuple, camp: str = None,
                 mode: str = '3d', health: int = 10, attack_power: int = 1,
                 controller=None, mana: int = 10, mana_cost: int = 1):
        """
        初始化战斗单元。
        """
        super().__init__(world, name, initial_pos, camp, "2d", health, 0, controller)
        self.type = "Base"

    def move(self, delta: tuple) -> tuple[bool, str]:
        return False, "基地无法移动"

    def attack(self, target: 'Agent') -> tuple[bool, int]:
        return False, -1, None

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



class BomberDrone(CombatUnit):
    """
    炸弹无人机（3D模式）
    
    特性：
    - 只能打击自己坐标正下方 z=0 的点
    - 高伤害
    - 直线遮挡检测（只检查障碍物，不检查实体）
    """
    
    def __init__(self, world, name: str, initial_pos: tuple, camp: str = None, mode: str = '3d',
                 health: int = 1, attack_power: int = 5, controller=None,
                 mana: int = 10, mana_cost: int = 1,
                 start_color: tuple = (255, 165, 0, 255),
                 end_color: tuple = (255, 0, 0, 255)):
        """
        初始化炸弹无人机。
        
        :param initial_pos: 初始位置，z 坐标应该 > 0
        """
        super().__init__(world, name, initial_pos, camp, '3d', health, attack_power,
                         controller, mana, mana_cost)
        
        self.start_color = start_color
        self.end_color = end_color
        self.type = "BomberDrone"
    
    def get_bomb_target_pos(self) -> tuple:
        """获取炸弹目标位置（正下方 z=0 的点）"""
        return (self.pos[0], self.pos[1], 0)
    
    def _get_entity_at_position(self, pos: tuple) -> str | None:
        """获取指定位置的实体名称"""
        if self.world.is_occupied_by_entity(pos):
            return self.world.entity_by_pos[pos]
        return None

    def _is_line_blocked_by_obstacle(self, target_pos: tuple) -> bool:
        """
        检查到目标的直线是否被静态障碍物遮挡（不检查实体）。
        """
        path = self.get_pierced_voxels(self.pos, target_pos)
        
        # 检查路径中间的点（排除起点和终点）
        for pos in path[1:-1]:
            if not self.world.staticground.is_static_empty(pos, mode=None):
                return True
        return False

    def attack(self, target: 'Agent' = None) -> tuple[bool, int, str]:
        """
        执行轰炸攻击。
        
        轰炸逻辑：
        1. 检查蓝量是否足够
        2. 检查直线路径上是否有障碍物遮挡（只检查障碍物）
        3. 攻击正下方 z=0 位置的实体（如果存在且为敌方）
        
        :param target: 可选参数，不使用
        :return: (success, remaining_health, target_name) 元组
        """
        # 1. 检查蓝量
        if not self.can_attack():
            return False, -1, ""
        
        # 2. 获取轰炸目标位置
        bomb_pos = self.get_bomb_target_pos()
        
        # 3. 检查直线路径上是否被障碍物遮挡
        if self._is_line_blocked_by_obstacle(bomb_pos):
            return False, -1, ""
        
        # 4. 检查目标位置是否有实体
        entity_name = self._get_entity_at_position(bomb_pos)
        
        if entity_name is None:
            # 没有目标，不消耗蓝量
            return False, -1, ""
        
        # 5. 获取目标实体
        if self.controller is None:
            return False, -1, entity_name
        
        actual_target = self.controller.agents.get(entity_name)
        if actual_target is None:
            return False, -1, entity_name
        
        # 6. 检查是否为敌方（同阵营不攻击）
        if actual_target.camp == self.camp and self.camp is not None:
            return False, -1, entity_name
        
        # 7. 执行攻击，消耗蓝量
        self.consume_mana()
        remaining_health = actual_target.be_attacked(self)
        
        return True, remaining_health, entity_name


class ArtilleryCar(CombatUnit):
    """
    火炮无人车（2D模式）
    
    特性：
    - 高后摇（需要多帧蓄力）
    - 高射程、高伤害
    - 只能攻击 z=0 平面内圆环范围内的目标
    - 抛物线轨迹，最大攻击仰角 45 度，初速度固定
    - 只检查障碍物遮挡，不检查实体遮挡
    """
    
    def __init__(self, world, name: str, initial_pos: tuple, camp: str = None, mode: str = '3d',
                 health: int = 5, attack_power: int = 4, controller=None,
                 mana: int = 80, mana_cost: int = 2,
                 windup_threshold: int = 5,
                 initial_velocity: float = 10.0,
                 gravity: float = 10.0,
                 min_elevation_angle: float = 15.0,
                 max_elevation_angle: float = 45.0,
                 start_color: tuple = (255, 255, 0, 255),
                 end_color: tuple = (255, 0, 0, 255)):
        """
        初始化火炮无人车。
        
        :param windup_threshold: 前摇阈值（需要蓄力的帧数）
        :param initial_velocity: 炮弹初速度（单位/秒）
        :param gravity: 重力加速度
        :param min_elevation_angle: 最小仰角（度）
        :param max_elevation_angle: 最大仰角（度），不超过45度
        """
        if initial_pos[2] != 0:
            initial_pos = (initial_pos[0], initial_pos[1], 0)
        
        super().__init__(world, name, initial_pos, camp, '2d', health, attack_power,
                         controller, mana, mana_cost)
        
        self.windup_threshold = windup_threshold
        self.windup_counter = 0
        self.current_target = None
        self.type = "ArtilleryCar"
        
        # 抛物线参数
        self.initial_velocity = initial_velocity
        self.gravity = gravity
        self.min_elevation_angle = math.radians(min(min_elevation_angle, max_elevation_angle))
        self.max_elevation_angle = math.radians(min(max_elevation_angle, 45.0))
        
        # 计算射程范围
        self._update_range()
        
        self.start_color = start_color
        self.end_color = end_color
    
    def _update_range(self):
        """根据仰角范围计算可攻击的射程范围"""
        v = self.initial_velocity
        g = self.gravity
        
        # R = v²sin(2θ)/g
        self.max_range = (v ** 2 * math.sin(2 * self.max_elevation_angle)) / g
        self.min_range = (v ** 2 * math.sin(2 * self.min_elevation_angle)) / g
    
    def _calculate_distance(self, target_pos: tuple) -> float:
        """计算到目标的水平距离"""
        dx = target_pos[0] - self.pos[0]
        dy = target_pos[1] - self.pos[1]
        return math.sqrt(dx ** 2 + dy ** 2)
    
    def _is_in_range(self, target_pos: tuple) -> bool:
        """检查目标是否在可攻击范围内（圆环范围）"""
        distance = self._calculate_distance(target_pos)
        return self.min_range <= distance <= self.max_range
    
    def _is_target_on_ground(self, target_pos: tuple) -> bool:
        """检查目标是否在地面（z=0）"""
        return target_pos[2] == 0
    
    def _calculate_elevation_angle(self, distance: float) -> float | None:
        """
        根据目标距离计算所需的发射仰角（低弹道解）。
        
        :param distance: 水平距离
        :return: 仰角（弧度），如果无法到达返回 None
        """
        v = self.initial_velocity
        g = self.gravity
        
        # sin(2θ) = d * g / v²
        sin_2theta = distance * g / (v ** 2)
        
        if sin_2theta > 1 or sin_2theta < 0:
            return None
        
        # 低弹道解：θ = arcsin(sin_2theta) / 2
        theta = math.asin(sin_2theta) / 2
        
        # 检查是否在允许的仰角范围内
        if theta < self.min_elevation_angle or theta > self.max_elevation_angle:
            return None
        
        return theta
    
    def get_parabolic_path(self, target_pos: tuple, num_samples: int = 50) -> list:
        """
        计算抛物线路径穿过的体素。
        
        :param target_pos: 目标位置
        :param num_samples: 采样点数量
        :return: 路径上的体素列表 [(x, y, z), ...]
        """
        my_pos = self.pos
        dx = target_pos[0] - my_pos[0]
        dy = target_pos[1] - my_pos[1]
        distance = math.sqrt(dx ** 2 + dy ** 2)
        
        if distance < 1e-6:
            return [my_pos, target_pos]
        
        # 计算发射角
        theta = self._calculate_elevation_angle(distance)
        if theta is None:
            return []
        
        # 水平方向单位向量
        ux = dx / distance
        uy = dy / distance
        
        v = self.initial_velocity
        g = self.gravity
        
        # 飞行时间 T = 2 * v * sin(θ) / g
        flight_time = 2 * v * math.sin(theta) / g
        
        # 沿时间采样
        path = []
        visited = set()
        
        for i in range(num_samples + 1):
            t = (i / num_samples) * flight_time
            
            # 水平距离
            r = v * math.cos(theta) * t
            # 高度
            z = v * math.sin(theta) * t - 0.5 * g * t ** 2
            
            # 3D坐标
            x = my_pos[0] + ux * r
            y = my_pos[1] + uy * r
            
            # 转换为整数体素坐标
            voxel = (round(x), round(y), max(0, round(z)))
            
            if voxel not in visited:
                visited.add(voxel)
                path.append(voxel)
        
        return path
    
    def _is_parabolic_blocked_by_obstacle(self, target_pos: tuple) -> bool:
        """
        检查抛物线路径是否被静态障碍物遮挡。
        """
        path = self.get_parabolic_path(target_pos)
        
        if not path:
            return True  # 无法计算路径视为被遮挡
        
        # 检查路径中间的点（排除起点和终点）
        for pos in path[1:-1]:
            if not self.world.staticground.is_static_empty(pos, mode=None):
                return True
        return False
    
    def _get_entity_at_position(self, pos: tuple) -> str | None:
        """获取指定位置的实体名称"""
        if self.world.is_occupied_by_entity(pos):
            return self.world.entity_by_pos[pos]
        return None
    
    def _reset_windup(self):
        """重置前摇状态"""
        self.windup_counter = 0
        self.current_target = None
    
    def attack(self, target: 'Agent') -> tuple[bool, list[int], list[str]]:
        """
        攻击目标代理，包含前摇机制和抛物线遮挡检测。
        
        前摇期间：只检查障碍物遮挡，遮挡则丢失目标
        攻击帧：只检查障碍物遮挡，不检查实体遮挡
        
        :param target: 要攻击的 Agent 实例
        :return: (success, remaining_health, target_name) 元组
        """
        # 1. 检查蓝量
        if not self.can_attack():
            self._reset_windup()
            return False, -1, target.name if target else ""
        
        # 2. 检查目标是否还在世界中
        if not target.is_logged_in:
            self._reset_windup()
            return False, -1, target.name
        
        # 3. 如果切换了目标，重置计数器
        if self.current_target is not target:
            self.windup_counter = 0
            self.current_target = target
        
        # 4. 获取目标位置
        try:
            target_pos = target.pos
        except RuntimeError:
            self._reset_windup()
            return False, -1, target.name
        
        # 5. 检查目标是否在地面
        if not self._is_target_on_ground(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 6. 检查是否在射程范围内
        if not self._is_in_range(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 7. 前摇期间：检查抛物线路径是否被障碍物遮挡
        if self._is_parabolic_blocked_by_obstacle(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 8. 增加前摇计数
        self.windup_counter += 1
        
        # 9. 如果还没达到阈值，攻击未发生
        if self.windup_counter < self.windup_threshold:
            return False, target.health, target.name
        
        # ========== 攻击帧 ==========
        
        # 10. 再次获取目标位置并检查
        try:
            target_pos = target.pos
        except RuntimeError:
            self._reset_windup()
            return False, -1, target.name
        
        if not self._is_target_on_ground(target_pos) or not self._is_in_range(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 11. 再次检查障碍物遮挡
        if self._is_parabolic_blocked_by_obstacle(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 12. 检查目标位置是否有实体
        entity_name = self._get_entity_at_position(target_pos)
        
        if entity_name is None:
            # 目标位置没有实体（目标可能移走了）
            self._reset_windup()
            return False, -1, target.name
        
        # 13. 获取目标位置的实体
        if self.controller is None:
            self._reset_windup()
            return False, -1, entity_name
        
        actual_target = self.controller.agents.get(entity_name)
        if actual_target is None:
            self._reset_windup()
            return False, -1, entity_name
        
        # 14. 检查是否为敌方（同阵营不攻击）
        if actual_target.camp == self.camp and self.camp is not None:
            self._reset_windup()
            return False, -1, entity_name
        
        # 15. 执行攻击（AOE范围伤害）
        self.consume_mana()

        # 主目标受击
        remaining_health = actual_target.be_attacked(self)
        hit_names = [entity_name]
        hit_healths = [remaining_health]

        # 范围内附加伤害（曼哈顿距离 <= 5）
        tx, ty = target_pos[0], target_pos[1]
        for name, agent in self.controller.agents.items():
            if name == entity_name:
                continue
            if not agent.is_logged_in:
                continue
            try:
                ax, ay = agent.pos[0], agent.pos[1]
            except RuntimeError:
                continue
            if abs(ax - tx) + abs(ay - ty) <= 5:
                rh = agent.be_attacked(self)
                hit_names.append(name)
                hit_healths.append(rh)

        self._reset_windup()
        return True, hit_healths, hit_names
    
    def get_range_info(self) -> dict:
        """获取射程信息"""
        return {
            'min_range': self.min_range,
            'max_range': self.max_range,
            'initial_velocity': self.initial_velocity,
            'min_elevation_angle_deg': math.degrees(self.min_elevation_angle),
            'max_elevation_angle_deg': math.degrees(self.max_elevation_angle)
        }

    def draw_self(self, draw, cx: int, cy: int, radius: float, color: tuple, border_color: tuple = None):
        """
        绘制火炮无人车的自定义形状：六边形（代表重型火炮）
        
        :param draw: ImageDraw 对象
        :param cx: 中心点 x 坐标（图像坐标）
        :param cy: 中心点 y 坐标（图像坐标）
        :param radius: 绘制半径
        :param color: 填充颜色
        :param border_color: 边框颜色
        """
        # 六边形的六个顶点
        points = []
        for i in range(6):
            angle = math.radians(60 * i - 90)  # 从顶部开始
            px = cx + radius * math.cos(angle)
            py = cy + radius * math.sin(angle)
            points.append((px, py))
        
        draw.polygon(points, fill=color, outline=border_color)


class GunCar(CombatUnit):
    """
    机枪无人车（2D模式）
    
    特性：
    - 低后摇（快速射击）
    - 低射程、低伤害
    - 直线攻击
    - 只能打地面目标（z=0）
    """
    
    def __init__(self, world, name: str, initial_pos: tuple, camp: str = None, mode: str = '3d',
                 health: int = 3, attack_power: int = 1, controller=None,
                 mana: int = 50, mana_cost: int = 1,
                 windup_threshold: int = 1,
                 max_range: float = 5.0,
                 start_color: tuple = (0, 255, 255, 255),
                 end_color: tuple = (255, 255, 0, 255)):
        """
        初始化机枪无人车。
        
        :param windup_threshold: 前摇阈值，默认1（快速射击）
        :param max_range: 最大射程
        """
        if initial_pos[2] != 0:
            initial_pos = (initial_pos[0], initial_pos[1], 0)
        
        super().__init__(world, name, initial_pos, camp, '2d', health, attack_power,
                         controller, mana, mana_cost)
        
        self.windup_threshold = windup_threshold
        self.windup_counter = 0
        self.current_target = None
        self.max_range = max_range
        self.type = "GunCar"
        
        self.start_color = start_color
        self.end_color = end_color
    
    def _calculate_distance(self, target_pos: tuple) -> float:
        """计算到目标的距离"""
        dx = target_pos[0] - self.pos[0]
        dy = target_pos[1] - self.pos[1]
        return math.sqrt(dx ** 2 + dy ** 2)
    
    def _is_in_range(self, target_pos: tuple) -> bool:
        """检查目标是否在射程内"""
        return self._calculate_distance(target_pos) <= self.max_range
    
    def _is_target_on_ground(self, target_pos: tuple) -> bool:
        """检查目标是否在地面"""
        return target_pos[2] == 0
    
    def _is_line_blocked_by_obstacle(self, target_pos: tuple) -> bool:
        """检查到目标的连线是否被静态障碍物遮挡"""
        path = self.get_pierced_voxels(self.pos, target_pos)
        
        for pos in path[1:-1]:
            if not self.world.staticground.is_static_empty(pos, mode=None):
                return True
        return False
    
    def _get_first_entity_on_line(self, target_pos: tuple) -> str | None:
        """获取连线上第一个碰到的实体名称"""
        path = self.get_pierced_voxels(self.pos, target_pos)
        
        for pos in path[1:]:
            if self.world.is_occupied_by_entity(pos):
                return self.world.entity_by_pos[pos]
        return None
    
    def _reset_windup(self):
        """重置前摇状态"""
        self.windup_counter = 0
        self.current_target = None
    
    def attack(self, target: 'Agent') -> tuple[bool, int, str]:
        """
        攻击目标代理，直线射击。
        
        前摇期间：只检查障碍物遮挡，遮挡则丢失目标
        攻击帧：检查障碍物和实体遮挡，第一个实体和目标同阵营才攻击
        
        :param target: 要攻击的 Agent 实例
        :return: (success, remaining_health, target_name) 元组
        """
        # 1. 检查蓝量
        if not self.can_attack():
            self._reset_windup()
            return False, -1, target.name if target else ""
        
        # 2. 检查目标是否还在世界中
        if not target.is_logged_in:
            self._reset_windup()
            return False, -1, target.name
        
        # 3. 如果切换了目标，重置计数器
        if self.current_target is not target:
            self.windup_counter = 0
            self.current_target = target
        
        # 4. 获取目标位置
        try:
            target_pos = target.pos
        except RuntimeError:
            self._reset_windup()
            return False, -1, target.name
        
        # 5. 检查目标是否在地面
        if not self._is_target_on_ground(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 6. 检查是否在射程内
        if not self._is_in_range(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 7. 前摇期间：检查连线是否被障碍物遮挡
        if self._is_line_blocked_by_obstacle(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 8. 增加前摇计数
        self.windup_counter += 1
        
        # 9. 如果还没达到阈值，攻击未发生
        if self.windup_counter < self.windup_threshold:
            return False, target.health, target.name
        
        # ========== 攻击帧 ==========
        
        # 10. 再次检查障碍物遮挡
        if self._is_line_blocked_by_obstacle(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 11. 找到连线上第一个碰到的实体
        first_entity_name = self._get_first_entity_on_line(target_pos)
        
        if first_entity_name is None:
            self._reset_windup()
            return False, -1, target.name
        
        # 12. 判断第一个碰到的实体是否和目标同阵营
        if first_entity_name == target.name:
            # 第一个碰到的就是目标，执行攻击
            self.consume_mana()
            remaining_health = target.be_attacked(self)
            self._reset_windup()
            return True, remaining_health, target.name
        else:
            # 检查是否和目标同阵营
            if self._is_same_camp(first_entity_name, target):
                # 同阵营，攻击它
                actual_target = self.controller.agents[first_entity_name]
                self.consume_mana()
                remaining_health = actual_target.be_attacked(self)
                self._reset_windup()
                return True, remaining_health, first_entity_name
            else:
                # 不同阵营（友方挡住），重置
                self._reset_windup()
                return False, -1, target.name

    def draw_self(self, draw, cx: int, cy: int, radius: float, color: tuple, border_color: tuple = None):
        """
        绘制机枪无人车的自定义形状：三角形（代表快速机枪）
        
        :param draw: ImageDraw 对象
        :param cx: 中心点 x 坐标（图像坐标）
        :param cy: 中心点 y 坐标（图像坐标）
        :param radius: 绘制半径
        :param color: 填充颜色
        :param border_color: 边框颜色
        """
        # 等边三角形，顶点朝上
        points = [
            (cx, cy - radius),                          # 顶点
            (cx - radius * 0.866, cy + radius * 0.5),   # 左下
            (cx + radius * 0.866, cy + radius * 0.5)    # 右下
        ]
        draw.polygon(points, fill=color, outline=border_color)


class AntiDroneCar(CombatUnit):
    """
    反无人机无人车（2D模式）
    
    特性：
    - 中等射速（中等后摇）
    - 中等射程、中等伤害
    - 射线攻击（直线）
    - 可以打地面或空中目标（3D射击能力）
    """
    
    def __init__(self, world, name: str, initial_pos: tuple, camp: str = None, mode: str = '2d',
                 health: int = 4, attack_power: int = 2, controller=None,
                 mana: int = 30, mana_cost: int = 1,
                 windup_threshold: int = 2,
                 max_range: float = 8.0,
                 start_color: tuple = (128, 0, 255, 255),
                 end_color: tuple = (255, 0, 128, 255)):
        """
        初始化反无人机无人车。
        
        :param windup_threshold: 前摇阈值，默认2（中等射速）
        :param max_range: 最大射程
        """
        if initial_pos[2] != 0:
            initial_pos = (initial_pos[0], initial_pos[1], 0)
        
        super().__init__(world, name, initial_pos, camp, '2d', health, attack_power,
                         controller, mana, mana_cost)
        
        self.windup_threshold = windup_threshold
        self.windup_counter = 0
        self.current_target = None
        self.max_range = max_range
        self.type = "AntiDroneCar"
        
        self.start_color = start_color
        self.end_color = end_color
    
    def _calculate_distance_3d(self, target_pos: tuple) -> float:
        """计算到目标的3D距离"""
        dx = target_pos[0] - self.pos[0]
        dy = target_pos[1] - self.pos[1]
        dz = target_pos[2] - self.pos[2]
        return math.sqrt(dx ** 2 + dy ** 2 + dz ** 2)
    
    def _is_in_range(self, target_pos: tuple) -> bool:
        """检查目标是否在射程内（3D距离）"""
        return self._calculate_distance_3d(target_pos) <= self.max_range
    
    def _is_line_blocked_by_obstacle(self, target_pos: tuple) -> bool:
        """检查到目标的连线是否被静态障碍物遮挡"""
        path = self.get_pierced_voxels(self.pos, target_pos)
        
        for pos in path[1:-1]:
            if not self.world.staticground.is_static_empty(pos, mode=None):
                return True
        return False
    
    def _get_first_entity_on_line(self, target_pos: tuple) -> str | None:
        """获取连线上第一个碰到的实体名称"""
        path = self.get_pierced_voxels(self.pos, target_pos)
        
        for pos in path[1:]:
            if self.world.is_occupied_by_entity(pos):
                return self.world.entity_by_pos[pos]
        return None
    
    def _reset_windup(self):
        """重置前摇状态"""
        self.windup_counter = 0
        self.current_target = None
    
    def attack(self, target: 'Agent') -> tuple[bool, int, str]:
        """
        攻击目标代理，3D射线攻击，可打击空中或地面目标。
        
        前摇期间：只检查障碍物遮挡，遮挡则丢失目标
        攻击帧：检查障碍物和实体遮挡，第一个实体和目标同阵营才攻击
        
        :param target: 要攻击的 Agent 实例
        :return: (success, remaining_health, target_name) 元组
        """
        # 1. 检查蓝量
        if not self.can_attack():
            self._reset_windup()
            return False, -1, target.name if target else ""
        
        # 2. 检查目标是否还在世界中
        if not target.is_logged_in:
            self._reset_windup()
            return False, -1, target.name
        
        # 3. 如果切换了目标，重置计数器
        if self.current_target is not target:
            self.windup_counter = 0
            self.current_target = target
        
        # 4. 获取目标位置
        try:
            target_pos = target.pos
        except RuntimeError:
            self._reset_windup()
            return False, -1, target.name
        
        # 5. 检查是否在射程内（3D距离）
        if not self._is_in_range(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 6. 前摇期间：检查连线是否被障碍物遮挡
        if self._is_line_blocked_by_obstacle(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 7. 增加前摇计数
        self.windup_counter += 1
        
        # 8. 如果还没达到阈值，攻击未发生
        if self.windup_counter < self.windup_threshold:
            return False, target.health, target.name
        
        # ========== 攻击帧 ==========
        
        # 9. 再次检查障碍物遮挡
        if self._is_line_blocked_by_obstacle(target_pos):
            self._reset_windup()
            return False, -1, target.name
        
        # 10. 找到连线上第一个碰到的实体
        first_entity_name = self._get_first_entity_on_line(target_pos)
        
        if first_entity_name is None:
            self._reset_windup()
            return False, -1, target.name
        
        # 11. 判断第一个碰到的实体是否和目标同阵营
        if first_entity_name == target.name:
            # 第一个碰到的就是目标，执行攻击
            self.consume_mana()
            remaining_health = target.be_attacked(self)
            self._reset_windup()
            return True, remaining_health, target.name
        else:
            # 检查是否和目标同阵营
            if self._is_same_camp(first_entity_name, target):
                # 同阵营，攻击它
                actual_target = self.controller.agents[first_entity_name]
                self.consume_mana()
                remaining_health = actual_target.be_attacked(self)
                self._reset_windup()
                return True, remaining_health, first_entity_name
            else:
                # 不同阵营（友方挡住），重置
                self._reset_windup()
                return False, -1, target.name

    def draw_self(self, draw, cx: int, cy: int, radius: float, color: tuple, border_color: tuple = None):
        """
        绘制反无人机无人车的自定义形状：正方形（代表防空单位）
        
        :param draw: ImageDraw 对象
        :param cx: 中心点 x 坐标（图像坐标）
        :param cy: 中心点 y 坐标（图像坐标）
        :param radius: 绘制半径
        :param color: 填充颜色
        :param border_color: 边框颜色
        """
        # 正方形，边长为 radius * sqrt(2) 使其面积与圆形相近
        half_side = radius * 0.707  # sqrt(2)/2
        points = [
            (cx - half_side, cy - half_side),  # 左上
            (cx + half_side, cy - half_side),  # 右上
            (cx + half_side, cy + half_side),  # 右下
            (cx - half_side, cy + half_side)   # 左下
        ]
        draw.polygon(points, fill=color, outline=border_color)