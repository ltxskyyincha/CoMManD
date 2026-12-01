"""
L2 PhysicalConstraints - 物理约束层

对 StaticGround 的高级封装，用于管理动态实体和它们的物理约束。
维护了一个包含所有静态和动态障碍物的完整世界视图。
"""
import numpy as np
from Framework.L1_StaticGround.staticground import StaticGround


class PhysicalConstraints:
    """
    物理约束层：管理动态实体及其与静态地形的交互
    """
    
    def __init__(self, ground_data):
        """
        初始化物理约束层。

        :param ground_data: 三维地图数据。
        """
        # 初始化底层的静态地形
        self.staticground = StaticGround(ground_data)
        
        # 使用字典快速查询实体
        self.entity_by_name = {}  # 通过名称查找位置: { 'name': (x, y, z) }
        self.entity_by_pos = {}   # 通过位置查找名称: { (x, y, z): 'name' }
        
        # 维护一个只包含动态实体的地图，True 表示被占用
        self.dynamic_ground = np.zeros_like(self.staticground.ground, dtype=bool)
    

    def login(self, name: str, position: tuple):
        """
        注册一个新实体到地图上，并更新动态地图。

        :param name: 实体的唯一名称。
        :param position: 实体的三维坐标 (x, y, z)。
        :raises ValueError: 如果名称已存在、坐标是障碍物或坐标已被占用。
        """
        if name in self.entity_by_name:
            raise ValueError(f"实体 '{name}' 已存在。")
        
        # 检查静态地图，确保登录位置不是墙壁或越界
        if not self.staticground.is_static_empty(position):
            raise ValueError(f"无法在静态障碍物或越界位置 {position} 登录。")
            
        # 检查动态地图，确保登录位置没有其他实体
        if self.is_occupied_by_entity(position):
            existing_entity = self.entity_by_pos[position]
            raise ValueError(f"位置 {position} 已被实体 '{existing_entity}' 占用。")

        # 注册实体到查询字典
        self.entity_by_name[name] = position
        self.entity_by_pos[position] = name
        # 在动态地图上标记该位置被占用
        self.dynamic_ground[position] = True

    def logout(self, name: str):
        """
        从地图上移除一个实体，并更新动态地图。

        :param name: 要移除的实体的名称。
        :raises ValueError: 如果实体名称不存在。
        """
        if name not in self.entity_by_name:
            raise ValueError(f"实体 '{name}' 不存在，无法登出。")
        
        position = self.entity_by_name[name]
        
        # 从查询字典中移除实体
        del self.entity_by_name[name]
        del self.entity_by_pos[position]
        # 在动态地图上标记该位置为空闲
        self.dynamic_ground[position] = False
    
    def move(self, name: str, delta: tuple, mode: str = None) -> tuple:
        """
        移动一个实体，并在成功时更新动态地图。

        :param name: 要移动的实体的名称。
        :param delta: 坐标的变化量 (dx, dy, dz)。
        :param mode: 可选，'2d' 或 '3d'。传递给 is_empty 以检查对应的 blocks 区域。
        :return: 一个元组 (success: bool, message: str)。
        """
        if name not in self.entity_by_name:
            return False, f"错误: 实体 '{name}' 不存在。"
        
        is_valid_delta = (
            isinstance(delta, tuple) and len(delta) == 3 and
            all(d in [-1, 0, 1] for d in delta) and
            sum(abs(d) for d in delta) == 1
        )
        if not is_valid_delta:
            return False, f"错误: 无效的移动增量 {delta}。"

        current_pos = self.entity_by_name[name]
        new_pos = (current_pos[0] + delta[0], current_pos[1] + delta[1], current_pos[2] + delta[2])
        
        # 使用 is_empty 检查目标位置是否完全空闲（传递 mode 参数）
        if self.is_empty(new_pos, mode=mode):
            # 更新位置记录
            del self.entity_by_pos[current_pos]
            self.entity_by_pos[new_pos] = name
            self.entity_by_name[name] = new_pos
            # 更新动态地图
            self.dynamic_ground[current_pos] = False
            self.dynamic_ground[new_pos] = True
            return True, f"实体 '{name}' 已从 {current_pos} 移动到 {new_pos}。"
        else:
            # 返回详细的错误信息
            if not self.staticground.is_static_empty(new_pos, mode=mode):
                return False, f"移动失败: 目标位置 {new_pos} 是静态障碍物或越界。"
            elif self.is_occupied_by_entity(new_pos):
                occupant = self.entity_by_pos[new_pos]
                return False, f"移动失败: 目标位置 {new_pos} 被 '{occupant}' 占用。"
            else:
                return False, f"移动失败: 未知原因导致目标位置 {new_pos} 不为空。"

    def is_occupied_by_entity(self, position: tuple) -> bool:
        """判断一个位置是否被动态实体占用"""
        return position in self.entity_by_pos

    def is_empty(self, position: tuple, mode: str = None) -> bool:
        """
        判断一个位置在物理世界中是否完全为空。
        
        :param position: 要检查的三维坐标 (x, y, z)
        :param mode: 可选，'2d' 或 '3d'。传递给底层 staticground 以检查对应的 blocks 区域
        :return: 如果完全为空则返回 True，否则返回 False
        """
        # 静态检查（包括 blocks_for_{mode} 区域）由底层处理
        if not self.staticground.is_static_empty(position, mode=mode):
            return False
        # 动态实体检查
        if self.is_occupied_by_entity(position):
            return False
        return True

    def get_valid_neighbors(self, position: tuple, mode: str = '3d') -> list:
        """
        获取一个点的所有在物理世界中完全为空的相邻点。

        :param position: 中心点的三维坐标 (x, y, z)
        :param mode: '2d' 或 '3d'，传递给底层以决定方向和障碍物检查
        :return: 一个包含所有空闲邻居坐标的列表
        """
        # 静态邻居检查（包括 blocks_for_{mode}）由底层处理
        static_neighbors = self.staticground.get_valid_neighbors(position, mode=mode)
        
        # 过滤掉被动态实体占用的点
        free_neighbors = [
            n for n in static_neighbors if not self.is_occupied_by_entity(n)
        ]
        return free_neighbors