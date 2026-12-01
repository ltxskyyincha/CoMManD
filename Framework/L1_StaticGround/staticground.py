"""
L1 StaticGround - 静态地形层

表示静态三维空间，管理地图数据和区域标记。
"""
import numpy as np

# 方向常量
_DIRECTIONS_2D = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]
_DIRECTIONS_3D = [
    (1, 0, 0), (-1, 0, 0),   # X轴
    (0, 1, 0), (0, -1, 0),   # Y轴
    (0, 0, 1), (0, 0, -1)    # Z轴
]


class StaticGround:
    """
    静态地形层：管理三维地图和区域标记
    """
    
    def __init__(self, ground_data):
        """
        初始化 StaticGround 对象。

        :param ground_data: 三维的 python 列表或 numpy 数组 (维度顺序: x, y, z)。
        """
        if not isinstance(ground_data, (list, np.ndarray)):
            raise TypeError("ground_data 必须是列表或 numpy 数组。")
        
        # 使用 bool 类型最节省内存
        ground_array = np.asarray(ground_data, dtype=bool)
        
        if ground_array.ndim != 3:
            raise ValueError(f"输入数据必须是三维的，但当前维度为 {ground_array.ndim}。")
        
        self.ground = ground_array
        self.dims = self.ground.shape
        
        # 用于存储区域标记的字典: { 'region_name': np.ndarray }
        self.region_markers = {}
        
        # 反向索引：position -> set of region names
        self._position_to_regions = {}

        # 预计算的可通行性数组: {None: array, '2d': array, '3d': array}
        self._passable_maps = {}
        self._rebuild_passable_maps()

        

    def _rebuild_passable_maps(self):
        """
        重建预计算的可通行性数组。
        将 ground 障碍和 blocks_for_{mode} 区域合并烘焙为布尔数组，
        寻路时只需一次数组索引即可判断静态可通行性。
        """
        base = ~self.ground  # 非障碍物 = 可通行

        self._passable_maps[None] = base

        if 'blocks_for_2d' in self.region_markers:
            self._passable_maps['2d'] = base & ~self.region_markers['blocks_for_2d']
        else:
            self._passable_maps['2d'] = base

        if 'blocks_for_3d' in self.region_markers:
            self._passable_maps['3d'] = base & ~self.region_markers['blocks_for_3d']
        else:
            self._passable_maps['3d'] = base

    
        
    

    def is_static_empty(self, position: tuple, mode: str = None) -> bool:
        """
        判断一个点在静态地图上是否为空。
        
        检查内容：
        1. 边界检查
        2. 基础障碍物（ground 数组）
        3. 如果指定了 mode，还会检查 blocks_for_{mode} 区域
        
        :param position: 要检查的三维坐标 (x, y, z)
        :param mode: 可选，'2d' 或 '3d'。如果指定，会额外检查 blocks_for_{mode} 区域
        :return: 如果为空则返回 True，否则返回 False
        """
        x, y, z = position
        if not (0 <= x < self.dims[0] and 0 <= y < self.dims[1] and 0 <= z < self.dims[2]):
            return False
        return bool(self._passable_maps[mode][x, y, z])

    def get_valid_neighbors(self, position: tuple, mode: str = '3d') -> list:
        """
        获取一个点的所有在静态地图上有效的相邻点。
        会根据 mode 检查对应的 blocks_for_{mode} 区域。
        
        :param position: 中心点坐标
        :param mode: '2d' 或 '3d'，决定邻居方向和障碍物检查
        :return: 有效邻居坐标列表
        """
        x, y, z = position
        neighbors = []
        
        directions = _DIRECTIONS_2D if mode == '2d' else _DIRECTIONS_3D

        for dx, dy, dz in directions:
            neighbor_pos = (x + dx, y + dy, z + dz)
            # 传递 mode 参数，以便检查 blocks_for_{mode} 区域
            if self.is_static_empty(neighbor_pos, mode=mode):
                neighbors.append(neighbor_pos)
        return neighbors

    # ==================== 区域标记管理 ====================

    def _add_to_reverse_index(self, name: str, marker_array: np.ndarray):
        """将区域标记添加到反向索引"""
        marked_positions = np.argwhere(marker_array)
        
        for pos_array in marked_positions:
            pos = tuple(pos_array)
            if pos not in self._position_to_regions:
                self._position_to_regions[pos] = set()
            self._position_to_regions[pos].add(name)
    
    def _remove_from_reverse_index(self, name: str):
        """从反向索引中移除区域标记"""
        positions_to_remove = []
        for pos, region_set in self._position_to_regions.items():
            region_set.discard(name)
            if not region_set:
                positions_to_remove.append(pos)
        
        for pos in positions_to_remove:
            del self._position_to_regions[pos]
            
    def add_region_marker(self, name: str, data):
        """
        添加或更新一个区域标记。
        
        :param name: 区域标记的名称。
        :param data: 与 ground 同样大小的列表或数组。
        """

        is_flag = name.startswith("flag_")

        if not isinstance(data, (list, np.ndarray)):
            raise TypeError("区域标记数据必须是列表或 numpy 数组。")
        
        marker_array = np.asarray(data, dtype=bool)
        
        if marker_array.ndim != 3:
            raise ValueError(f"区域标记数据必须是三维的，但当前维度为 {marker_array.ndim}。")
        
        if marker_array.shape != self.dims:
            raise ValueError(f"区域标记数据的形状 {marker_array.shape} 与地图维度 {self.dims} 不匹配。")

        # 旗帜区域约束检查
        if is_flag:
            # 只能在 z=0 平面
            if np.any(marker_array[:, :, 1:]):
                raise ValueError(f"旗帜区域 '{name}' 只能在 z=0 平面定义。")
            
            # 必须有且仅有 1 个 True
            true_count = np.sum(marker_array)
            if true_count != 1:
                raise ValueError(f"旗帜区域 '{name}' 必须有且仅有 1 个标记位置，当前有 {true_count} 个。")

        # 地表材质约束检查
        ground_materials = {"water", "sand", "wood"}
        
        if name in ground_materials:
            # 只能在 z=0 平面
            if np.any(marker_array[:, :, 1:]):
                raise ValueError(f"区域 '{name}' 只能在 z=0 平面定义。")
            
            # 互斥性检查
            overlap_check_layer = self.ground[:, :, 0].astype(np.int8)
            overlap_check_layer += marker_array[:, :, 0].astype(np.int8)
            
            for mat in ground_materials:
                if mat == name:
                    continue
                if mat in self.region_markers:
                    overlap_check_layer += self.region_markers[mat][:, :, 0].astype(np.int8)
            
            if np.any(overlap_check_layer > 1):
                raise ValueError(f"区域 '{name}' 与其他材质发生重叠。")

        self._update_region_storage(name, marker_array)
        
        # water 自动添加 blocks_for_2d
        if name == "water":
            self._update_region_storage("blocks_for_2d", marker_array)
        
        # 如果涉及 blocks 区域，重建可通行性数组
        if name in ("water", "blocks_for_2d", "blocks_for_3d"):
            self._rebuild_passable_maps()


    def remove_region_marker(self, name: str):
        """删除指定名称的区域标记。"""
        self._remove_region_storage(name)
        
        if name == "water":
            if "blocks_for_2d" in self.region_markers:
                self._remove_region_storage("blocks_for_2d")
        
        if name in ("water", "blocks_for_2d", "blocks_for_3d"):
            self._rebuild_passable_maps()

    def _update_region_storage(self, name: str, marker_array: np.ndarray):
        """内部方法：更新存储和反向索引"""
        if name in self.region_markers:
            self._remove_from_reverse_index(name)
        
        self.region_markers[name] = marker_array
        self._add_to_reverse_index(name, marker_array)

    def _remove_region_storage(self, name: str):
        """内部方法：删除存储和反向索引"""
        if name not in self.region_markers:
            raise KeyError(f"区域标记 '{name}' 不存在，无法删除。")
        
        self._remove_from_reverse_index(name)
        del self.region_markers[name]

    def is_in_region(self, name: str, position: tuple) -> bool:
        """判断指定位置是否在某个区域标记内。"""
        if name not in self.region_markers:
            raise KeyError(f"区域标记 '{name}' 不存在。")
        
        x, y, z = position
        if not (0 <= x < self.dims[0] and 0 <= y < self.dims[1] and 0 <= z < self.dims[2]):
            raise IndexError(f"位置 {position} 超出地图边界 {self.dims}。")
        
        if position in self._position_to_regions:
            return name in self._position_to_regions[position]
        return False

    def get_regions_at_position(self, position: tuple) -> list:
        """获取指定位置所在的所有区域标记的名称。"""
        x, y, z = position
        if not (0 <= x < self.dims[0] and 0 <= y < self.dims[1] and 0 <= z < self.dims[2]):
            raise IndexError(f"位置 {position} 超出地图边界 {self.dims}。")
        
        if position in self._position_to_regions:
            return list(self._position_to_regions[position])
        return []
    
    def get_region_positions(self, name: str) -> list:
        """
        获取指定区域标记的所有坐标。
        
        :param name: 区域标记的名称
        :return: 该区域所有标记位置的坐标列表 [(x1, y1, z1), (x2, y2, z2), ...]
                如果区域不存在，返回空列表
        """
        if name not in self.region_markers:
            return []
        
        marked_positions = np.argwhere(self.region_markers[name])
        return [tuple(int(coord) for coord in pos) for pos in marked_positions]