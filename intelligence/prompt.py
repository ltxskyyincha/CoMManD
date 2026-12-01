system_description = """
整个系统包含5个智能：
decision_intelligence: 决策智能，用于处理人类输入的高级战略目标与综合战局分析，发布任务交给任务管理智能进行处理
task_management_intelligence: 任务管理智能，用于综合管理当前阵营的所有任务，包括新旧任务合并，任务执行状态监督管理
parallel_judgment_intelligence: 并行判断智能，综合局势与空闲实体数量，用于判断当前任务列表中，可以并行执行的任务，并交给分配智能进行处理
assign_intelligence: 分配智能，接收可并行执行的任务，动态创建或解散队伍，分配任务到各个小队，并通知小队处理任务
team_intelligence: 队内智能，每个小队都有该智能，用于处理该小队的任务
"""

import numpy as np


class MapDescription:
    """地图描述单例。传入 numpy 三维数组后，自动根据形状生成描述文本。"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._shape = None
        return cls._instance

    def set_map(self, map_array: np.ndarray) -> None:
        """传入三维地图数组，例如 shape 为 (196, 196, 10) 的数组。"""
        if map_array.ndim != 3:
            raise ValueError(f"期望三维数组，实际维度为 {map_array.ndim}")
        self._shape = map_array.shape

    def __str__(self) -> str:
        if self._shape is None:
            raise RuntimeError("尚未设置地图数组，请先调用 map_description.set_map(array)")
        x, y, z = self._shape
        return f"""
整个地图对应于一个{x}x{y}x{z}的区域。
从俯视图上看，左下角为(0,0,0)，右下角为({x - 1},0,0)，左上角为(0,{y - 1},0)，右上角为({x - 1},{y - 1},0)。高度值(z)最大为{z - 1}。
2D兵种无法在水域上通行，无法穿过障碍物；3D兵种可以任意移动。
"""

    __repr__ = __str__


# 单例实例，保持原有导入名不变
map_description = MapDescription()