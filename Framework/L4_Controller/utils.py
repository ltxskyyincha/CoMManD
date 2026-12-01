"""
L4 Controller 工具函数
包含 Agent 的寻路和靠近指令函数（支持带权重地图）

所有函数直接返回结果:
- 成功: ((dx, dy, dz), path_cost)
- 失败/无需移动: ((0, 0, 0), 0)
"""
import heapq
from Framework.L3_Agent.agent import Agent
import numpy as np

# ==================== Cython 加速模块导入（带回退） ====================

try:
    from Framework.L0_utils.astar_core.astar_core import (
        a_star_pathfind_2d as _cython_a_star_2d,
        a_star_pathfind_3d as _cython_a_star_3d,
        find_nearest_reachable_2d as _cython_approach_2d,
        find_nearest_reachable_3d as _cython_approach_3d,
    )

    from Framework.L0_utils.astar_core.astar_core import (
        general_astar_2d as _cython_general_2d,
        general_astar_3d as _cython_general_3d,
    )
    _USE_CYTHON = True
    _USE_CYTHON_GENERAL = True
except ImportError:
    _USE_CYTHON = False
    _USE_CYTHON_GENERAL = False
    print("⚠️  [L4_Controller/utils] Cython 加速模块未编译，使用纯 Python 寻路（速度较慢）。")
    print("   如需加速，请在项目根目录运行: python build_cython.py")


# 方向常量
_DIRECTIONS_2D = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]
_DIRECTIONS_3D = [
    (1, 0, 0), (-1, 0, 0),
    (0, 1, 0), (0, -1, 0),
    (0, 0, 1), (0, 0, -1)
]

_DEFAULT_MOVE_COST = 1


def _get_cost_map(agent: Agent) -> np.ndarray:
    ctrl = agent.controller
    current_version = ctrl._region_version
    if current_version != ctrl._cost_map_cache_version:
        ctrl._cost_map_cache.clear()
        ctrl._cost_map_cache_version = current_version
    cache_key = (agent.__class__, agent.mode, agent.camp)
    if cache_key not in ctrl._cost_map_cache:
        ctrl._cost_map_cache[cache_key] = _build_cost_map(agent)
    return ctrl._cost_map_cache[cache_key]



def _build_cost_map(agent: Agent) -> np.ndarray:
    sg = agent.world.staticground
    cost_map = np.ones(sg.dims, dtype=np.uint8)
    for region_name, region_array in sg.region_markers.items():
        behavior = agent.regional_behavior(region_name)
        if 'speed_decay' in behavior:
            val = int(behavior['speed_decay'])
            if val < 1:
                val = 1
            elif val > 255:
                val = 255
            cost_map[region_array] = val
    return cost_map





# ==================== 内部辅助函数 ====================

def _get_move_cost(agent: Agent, pos: tuple) -> float:
    behavior = agent.get_pos_behavior(pos)
    return behavior.get('speed_decay', _DEFAULT_MOVE_COST)

def _manhattan_distance(a: tuple, b: tuple) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])

def _get_passable_uint8(agent: Agent) -> np.ndarray:
    return agent.controller._frame_passable_maps_u8[agent.mode]

def _get_cost_map_u8(agent: Agent) -> np.ndarray:
    cost_map = _get_cost_map(agent)
    if cost_map.dtype != np.uint8:
        return cost_map.astype(np.uint8)
    return cost_map


def _get_passable_2d(agent: Agent) -> np.ndarray:
    ctrl = agent.controller
    frame = ctrl.current_frame
    if frame != ctrl._cache_frame:
        ctrl._passable_2d_cache.clear()
        ctrl._cost_map_2d_cache.clear()
        ctrl._cache_frame = frame
    mode = agent.mode
    if mode not in ctrl._passable_2d_cache:
        passable = ctrl._frame_passable_maps_u8[mode]
        ctrl._passable_2d_cache[mode] = np.ascontiguousarray(passable[:, :, 0])
    return ctrl._passable_2d_cache[mode]


def _get_cost_map_2d(agent: Agent) -> np.ndarray:
    ctrl = agent.controller
    frame = ctrl.current_frame
    if frame != ctrl._cache_frame:
        ctrl._passable_2d_cache.clear()
        ctrl._cost_map_2d_cache.clear()
        ctrl._cache_frame = frame
    cache_key = (agent.__class__, agent.mode, agent.camp)
    if cache_key not in ctrl._cost_map_2d_cache:
        cost_map = _get_cost_map_u8(agent)
        ctrl._cost_map_2d_cache[cache_key] = np.ascontiguousarray(cost_map[:, :, 0])
    return ctrl._cost_map_2d_cache[cache_key]


def _make_flat_helpers(dims):
    sy, sz = dims[1], dims[2]
    return sy * sz, sz

def _is_passable(world, pos: tuple, mode: str, start: tuple = None, end: tuple = None) -> bool:
    if pos == start or pos == end:
        return True
    return world.is_empty(pos, mode=mode)


# ==================== A* 寻路 ====================

def _a_star_pathfind(agent: Agent, target_pos: tuple) -> tuple:
    start = agent.pos
    end = target_pos
    mode = agent.mode

    if mode == '2d':
        if start[2] != 0:
            return ((0, 0, 0), 0)
        if end[2] != 0:
            end = (end[0], end[1], 0)

    if start == end:
        return ((0, 0, 0), 0)

    if _USE_CYTHON:
        if mode == '2d':
            passable_2d = _get_passable_2d(agent)
            cost_map_2d = _get_cost_map_2d(agent)
            return _cython_a_star_2d(passable_2d, cost_map_2d, start, end)
        else:
            passable = _get_passable_uint8(agent)
            cost_map = _get_cost_map_u8(agent)
            return _cython_a_star_3d(passable, cost_map, start, end)
    else:
        return _a_star_pathfind_python(agent, end)


def _a_star_pathfind_python(agent: Agent, target_pos: tuple) -> tuple:
    start = agent.pos
    end = target_pos
    world = agent.world
    mode = agent.mode
    dims = world.staticground.dims
    dx_max, dy_max, dz_max = dims
    directions = _DIRECTIONS_2D if mode == '2d' else _DIRECTIONS_3D
    cost_map = _get_cost_map(agent)
    passable = agent.controller._frame_passable_maps[mode]

    stride_x, stride_y = _make_flat_helpers(dims)
    sx, sy, sz = start
    ex, ey, ez = end
    start_flat = sx * stride_x + sy * stride_y + sz
    end_flat = ex * stride_x + ey * stride_y + ez

    dir_offsets = []
    for dx, dy, dz in directions:
        dir_offsets.append((dx, dy, dz, dx * stride_x + dy * stride_y + dz))

    def h(x, y, z):
        return abs(x - ex) + abs(y - ey) + abs(z - ez)

    g_score = {start_flat: 0.0}
    first_step = {start_flat: -1}
    visited = set()
    heap = [(h(sx, sy, sz), 0.0, start_flat, sx, sy, sz)]

    while heap:
        _, current_g, c_flat, cx, cy, cz = heapq.heappop(heap)
        if c_flat in visited:
            continue
        visited.add(c_flat)
        if c_flat == end_flat:
            idx = first_step[c_flat]
            if idx == -1:
                return ((0, 0, 0), 0)
            return (directions[idx], g_score[c_flat])
        for dir_idx, (dx, dy, dz, d_flat) in enumerate(dir_offsets):
            nx, ny, nz = cx + dx, cy + dy, cz + dz
            if not (0 <= nx < dx_max and 0 <= ny < dy_max and 0 <= nz < dz_max):
                continue
            n_flat = c_flat + d_flat
            if n_flat in visited:
                continue
            if not passable[nx, ny, nz]:
                if n_flat != start_flat and n_flat != end_flat:
                    continue
            move_cost = cost_map[nx, ny, nz]
            tentative_g = current_g + move_cost
            old_g = g_score.get(n_flat)
            if old_g is None or tentative_g < old_g:
                g_score[n_flat] = tentative_g
                if c_flat == start_flat:
                    first_step[n_flat] = dir_idx
                else:
                    first_step[n_flat] = first_step[c_flat]
                f_new = tentative_g + h(nx, ny, nz)
                heapq.heappush(heap, (f_new, tentative_g, n_flat, nx, ny, nz))
    return ((0, 0, 0), 0)


# ==================== 路径代价计算 ====================

def _get_path_cost(agent: Agent, start: tuple, end: tuple) -> float:
    if start == end:
        return 0
    if _USE_CYTHON:
        if agent.mode == '2d':
            passable_2d = _get_passable_2d(agent)
            cost_map_2d = _get_cost_map_2d(agent)
            direction, cost = _cython_a_star_2d(passable_2d, cost_map_2d, start, end)
        else:
            passable = _get_passable_uint8(agent)
            cost_map = _get_cost_map_u8(agent)
            direction, cost = _cython_a_star_3d(passable, cost_map, start, end)
        if direction == (0, 0, 0) and start != end:
            return float('inf')
        return cost
    else:
        return _get_path_cost_python(agent, start, end)


def _get_path_cost_python(agent: Agent, start: tuple, end: tuple) -> float:
    world = agent.world
    mode = agent.mode
    directions = _DIRECTIONS_2D if mode == '2d' else _DIRECTIONS_3D
    dims = world.staticground.dims
    cost_map = _get_cost_map(agent)
    passable = agent.controller._frame_passable_maps[mode]
    open_set = [(_manhattan_distance(start, end), 0, start)]
    g_score = {start: 0}
    visited = set()
    while open_set:
        _, current_g, current = heapq.heappop(open_set)
        if current in visited:
            continue
        visited.add(current)
        if current == end:
            return g_score[end]
        cx, cy, cz = current
        for dx, dy, dz in directions:
            nx, ny, nz = cx + dx, cy + dy, cz + dz
            neighbor = (nx, ny, nz)
            if not (0 <= nx < dims[0] and 0 <= ny < dims[1] and 0 <= nz < dims[2]):
                continue
            if neighbor in visited:
                continue
            if not passable[nx, ny, nz]:
                if neighbor != start and neighbor != end:
                    continue
            move_cost = cost_map[nx, ny, nz]
            tentative_g = g_score[current] + move_cost
            if tentative_g < g_score.get(neighbor, float('inf')):
                g_score[neighbor] = tentative_g
                f_score = tentative_g + _manhattan_distance(neighbor, end)
                heapq.heappush(open_set, (f_score, tentative_g, neighbor))
    return float('inf')


# ==================== 靠近搜索 ====================

def _find_nearest_reachable(agent: Agent, target_pos: tuple, max_cost: float = None) -> tuple:
    start = agent.pos
    if start == target_pos:
        return ((0, 0, 0), 0)
    if _USE_CYTHON:
        if agent.mode == '2d':
            passable_2d = _get_passable_2d(agent)
            cost_map_2d = _get_cost_map_2d(agent)
            return _cython_approach_2d(passable_2d, cost_map_2d, start, target_pos, max_cost)
        else:
            passable = _get_passable_uint8(agent)
            cost_map = _get_cost_map_u8(agent)
            return _cython_approach_3d(passable, cost_map, start, target_pos, max_cost)
    else:
        return _find_nearest_reachable_python(agent, target_pos, max_cost)


def _find_nearest_reachable_python(agent: Agent, target_pos: tuple, max_cost: float = None) -> tuple:
    start = agent.pos
    world = agent.world
    mode = agent.mode
    dims = world.staticground.dims
    dx_max, dy_max, dz_max = dims
    directions = _DIRECTIONS_2D if mode == '2d' else _DIRECTIONS_3D
    cost_map = _get_cost_map(agent)
    passable = agent.controller._frame_passable_maps[mode]
    stride_x, stride_y = _make_flat_helpers(dims)
    sx, sy, sz = start
    tx, ty, tz = target_pos
    start_flat = sx * stride_x + sy * stride_y + sz

    def h(x, y, z):
        return abs(x - tx) + abs(y - ty) + abs(z - tz)

    dir_offsets = []
    for dx, dy, dz in directions:
        dir_offsets.append((dx, dy, dz, dx * stride_x + dy * stride_y + dz))
    g_score = {start_flat: 0.0}
    first_step = {start_flat: -1}
    visited = set()
    start_h = h(sx, sy, sz)
    heap = [(start_h, 0.0, start_flat, sx, sy, sz)]
    best_flat = start_flat
    best_h = start_h

    while heap:
        f, current_g, c_flat, cx, cy, cz = heapq.heappop(heap)
        if c_flat in visited:
            continue
        visited.add(c_flat)
        current_h = h(cx, cy, cz)
        if current_h < best_h:
            best_h = current_h
            best_flat = c_flat
        if current_h <= 1:
            idx = first_step[c_flat]
            if idx == -1:
                return ((0, 0, 0), 0)
            return (directions[idx], g_score[c_flat])
        if max_cost is not None and current_g > max_cost:
            continue
        for dir_idx, (dx, dy, dz, d_flat) in enumerate(dir_offsets):
            nx, ny, nz = cx + dx, cy + dy, cz + dz
            if not (0 <= nx < dx_max and 0 <= ny < dy_max and 0 <= nz < dz_max):
                continue
            n_flat = c_flat + d_flat
            if n_flat in visited:
                continue
            if not passable[nx, ny, nz]:
                continue
            move_cost = cost_map[nx, ny, nz]
            tentative_g = current_g + move_cost
            old_g = g_score.get(n_flat)
            if old_g is None or tentative_g < old_g:
                g_score[n_flat] = tentative_g
                if c_flat == start_flat:
                    first_step[n_flat] = dir_idx
                else:
                    first_step[n_flat] = first_step[c_flat]
                f_new = tentative_g + h(nx, ny, nz)
                heapq.heappush(heap, (f_new, tentative_g, n_flat, nx, ny, nz))

    if best_flat == start_flat:
        return ((0, 0, 0), 0)
    idx = first_step[best_flat]
    if idx == -1:
        return ((0, 0, 0), 0)
    return (directions[idx], g_score[best_flat])


# ==================== Dijkstra 可达点搜索 ====================

def _find_reachable_points(agent: Agent, max_cost: float = None) -> dict:
    start = agent.pos
    world = agent.world
    mode = agent.mode
    dims = world.staticground.dims
    dx_max, dy_max, dz_max = dims
    directions = _DIRECTIONS_2D if mode == '2d' else _DIRECTIONS_3D
    cost_map = _get_cost_map(agent)
    passable = agent.controller._frame_passable_maps[mode]
    stride_x, stride_y = _make_flat_helpers(dims)
    sx, sy, sz = start
    start_flat = sx * stride_x + sy * stride_y + sz

    dir_offsets = []
    for dx, dy, dz in directions:
        dir_offsets.append((dx, dy, dz, dx * stride_x + dy * stride_y + dz))
    g_score = {start_flat: 0.0}
    first_step = {start_flat: -1}
    visited = set()
    heap = [(0.0, start_flat, sx, sy, sz)]

    while heap:
        current_cost, c_flat, cx, cy, cz = heapq.heappop(heap)
        if c_flat in visited:
            continue
        visited.add(c_flat)
        if max_cost is not None and current_cost > max_cost:
            continue
        for dir_idx, (dx, dy, dz, d_flat) in enumerate(dir_offsets):
            nx, ny, nz = cx + dx, cy + dy, cz + dz
            if not (0 <= nx < dx_max and 0 <= ny < dy_max and 0 <= nz < dz_max):
                continue
            n_flat = c_flat + d_flat
            if n_flat in visited:
                continue
            if not passable[nx, ny, nz]:
                continue
            move_cost = cost_map[nx, ny, nz]
            new_cost = current_cost + move_cost
            old_g = g_score.get(n_flat)
            if old_g is None or new_cost < old_g:
                g_score[n_flat] = new_cost
                if c_flat == start_flat:
                    first_step[n_flat] = dir_idx
                else:
                    first_step[n_flat] = first_step[c_flat]
                heapq.heappush(heap, (new_cost, n_flat, nx, ny, nz))

    result = {}
    for flat_key, cost in g_score.items():
        if flat_key not in visited:
            continue
        z = flat_key % dz_max
        remainder = flat_key // dz_max
        y = remainder % dy_max
        x = remainder // dy_max
        idx = first_step[flat_key]
        step = (0, 0, 0) if idx == -1 else directions[idx]
        result[(x, y, z)] = (cost, step)
    return result


# ==================== 公开 API: 寻路函数 ====================

def pathfind_to(agent: Agent, target_pos: tuple) -> tuple:
    if not agent.is_logged_in:
        raise RuntimeError(f"无法操作已登出的 Agent '{agent.name}'。")
    effective_target = target_pos
    if agent.mode == '2d' and target_pos[2] != 0:
        effective_target = (target_pos[0], target_pos[1], 0)
        print(f"ℹ️ 2D 模式: Agent '{agent.name}' 将目标 {target_pos} 调整为 {effective_target}")
    return _a_star_pathfind(agent, effective_target)

def pathfind_away(agent: Agent, target_pos: tuple) -> tuple:
    if not agent.is_logged_in:
        raise RuntimeError(f"无法操作已登出的 Agent '{agent.name}'。")
    current_pos = agent.pos
    world = agent.world
    mode = agent.mode
    effective_target = target_pos
    if mode == '2d' and target_pos[2] != 0:
        effective_target = (target_pos[0], target_pos[1], 0)
    neighbors = world.get_valid_neighbors(current_pos, mode=mode)
    if not neighbors:
        return ((0, 0, 0), 0)
    current_dist = _get_path_cost(agent, current_pos, effective_target)
    best_neighbor = None
    best_dist = current_dist
    for neighbor in neighbors:
        dist = _get_path_cost(agent, neighbor, effective_target)
        if dist > best_dist:
            best_dist = dist
            best_neighbor = neighbor
    if not best_neighbor:
        return ((0, 0, 0), 0)
    delta = (
        best_neighbor[0] - current_pos[0],
        best_neighbor[1] - current_pos[1],
        best_neighbor[2] - current_pos[2]
    )
    return (delta, best_dist)

def pathfind_to_agent(agent: Agent, target_agent: Agent) -> tuple:
    if not hasattr(target_agent, 'is_logged_in'):
        raise TypeError("寻路的目标必须是一个 Agent 实例。")
    if not target_agent.is_logged_in:
        raise ValueError(f"无法寻路到已登出的 Agent '{target_agent.name}'。")
    return pathfind_to(agent, target_agent.pos)

def pathfind_away_agent(agent: Agent, target_agent: Agent) -> tuple:
    if not hasattr(target_agent, 'is_logged_in'):
        raise TypeError("远离的目标必须是一个 Agent 实例。")
    if not target_agent.is_logged_in:
        raise ValueError(f"无法远离已登出的 Agent '{target_agent.name}'。")
    return pathfind_away(agent, target_agent.pos)


# ==================== 公开 API: 靠近函数 ====================

def approach_to(agent: Agent, target_pos: tuple, max_search_cost: float = None) -> tuple:
    if not agent.is_logged_in:
        raise RuntimeError(f"无法操作已登出的 Agent '{agent.name}'。")
    start = agent.pos
    mode = agent.mode
    effective_target = target_pos
    if mode == '2d' and target_pos[2] != 0:
        effective_target = (target_pos[0], target_pos[1], 0)
    if start == effective_target:
        return ((0, 0, 0), 0)
    return _find_nearest_reachable(agent, effective_target, max_search_cost)

def approach_to_agent(agent: Agent, target_agent: Agent, max_search_cost: float = None) -> tuple:
    if not hasattr(target_agent, 'is_logged_in'):
        raise TypeError("靠近的目标必须是一个 Agent 实例。")
    if not target_agent.is_logged_in:
        raise ValueError(f"无法靠近已登出的 Agent '{target_agent.name}'。")
    return approach_to(agent, target_agent.pos, max_search_cost)





# ==================== 纯 Python 通用 A* ====================

def _general_astar_python_2d(obstacle_map, cost_map, start, end):
    """纯 Python 2D A*，返回 (path, cost)。"""
    dx_max, dy_max = obstacle_map.shape
    sx, sy = start
    ex, ey = end

    # 边界检查
    if not (0 <= sx < dx_max and 0 <= sy < dy_max):
        return ([], 0.0)
    if not (0 <= ex < dx_max and 0 <= ey < dy_max):
        return ([], 0.0)
    # 障碍检查
    if obstacle_map[sx, sy] or obstacle_map[ex, ey]:
        return ([], 0.0)
    # 重合
    if sx == ex and sy == ey:
        return ([(sx, sy)], 0.0)

    directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    g_score = {(sx, sy): 0.0}
    parent = {(sx, sy): None}
    visited = set()

    def h(x, y):
        return abs(x - ex) + abs(y - ey)

    heap = [(h(sx, sy), 0.0, sx, sy)]

    while heap:
        _, cg, cx, cy = heapq.heappop(heap)
        pos = (cx, cy)
        if pos in visited:
            continue
        visited.add(pos)

        if cx == ex and cy == ey:
            # 重建路径
            path = []
            cur = (ex, ey)
            while cur is not None:
                path.append(cur)
                cur = parent[cur]
            path.reverse()
            return (path, g_score[(ex, ey)])

        for dx, dy in directions:
            nx, ny = cx + dx, cy + dy
            if not (0 <= nx < dx_max and 0 <= ny < dy_max):
                continue
            npos = (nx, ny)
            if npos in visited:
                continue
            if obstacle_map[nx, ny]:
                continue
            tentative_g = g_score[pos] + float(cost_map[nx, ny])
            if tentative_g < g_score.get(npos, float('inf')):
                g_score[npos] = tentative_g
                parent[npos] = pos
                heapq.heappush(heap, (tentative_g + h(nx, ny), tentative_g, nx, ny))

    return ([], 0.0)


def _general_astar_python_3d(obstacle_map, cost_map, start, end):
    """纯 Python 3D A*，返回 (path, cost)。"""
    dx_max, dy_max, dz_max = obstacle_map.shape
    sx, sy, sz = start
    ex, ey, ez = end

    if not (0 <= sx < dx_max and 0 <= sy < dy_max and 0 <= sz < dz_max):
        return ([], 0.0)
    if not (0 <= ex < dx_max and 0 <= ey < dy_max and 0 <= ez < dz_max):
        return ([], 0.0)
    if obstacle_map[sx, sy, sz] or obstacle_map[ex, ey, ez]:
        return ([], 0.0)
    if sx == ex and sy == ey and sz == ez:
        return ([(sx, sy, sz)], 0.0)

    directions = [(1,0,0), (-1,0,0), (0,1,0), (0,-1,0), (0,0,1), (0,0,-1)]

    g_score = {(sx, sy, sz): 0.0}
    parent = {(sx, sy, sz): None}
    visited = set()

    def h(x, y, z):
        return abs(x - ex) + abs(y - ey) + abs(z - ez)

    heap = [(h(sx, sy, sz), 0.0, sx, sy, sz)]

    while heap:
        _, cg, cx, cy, cz = heapq.heappop(heap)
        pos = (cx, cy, cz)
        if pos in visited:
            continue
        visited.add(pos)

        if cx == ex and cy == ey and cz == ez:
            path = []
            cur = (ex, ey, ez)
            while cur is not None:
                path.append(cur)
                cur = parent[cur]
            path.reverse()
            return (path, g_score[(ex, ey, ez)])

        for ddx, ddy, ddz in directions:
            nx, ny, nz = cx + ddx, cy + ddy, cz + ddz
            if not (0 <= nx < dx_max and 0 <= ny < dy_max and 0 <= nz < dz_max):
                continue
            npos = (nx, ny, nz)
            if npos in visited:
                continue
            if obstacle_map[nx, ny, nz]:
                continue
            tentative_g = g_score[pos] + float(cost_map[nx, ny, nz])
            if tentative_g < g_score.get(npos, float('inf')):
                g_score[npos] = tentative_g
                parent[npos] = pos
                heapq.heappush(heap, (tentative_g + h(nx, ny, nz), tentative_g, nx, ny, nz))

    return ([], 0.0)


# ==================== 公开 API ====================

def general_astar(obstacle_map: np.ndarray, cost_map: np.ndarray,
                  start: tuple, end: tuple) -> tuple:
    """
    通用 A* 寻路（自动识别 2D/3D）。

    参数:
        obstacle_map: bool 或 uint8 数组, True/非零 = 障碍物
        cost_map:     float 数组, 形状与 obstacle_map 相同, 每格移动代价
        start:        起点坐标 (x,y) 或 (x,y,z)
        end:          终点坐标 (x,y) 或 (x,y,z)

    返回:
        (path, cost):
            path: list[tuple] — 从起点到终点的完整路径坐标列表。
                  无路径或不合法时为 []，起终点重合时为 [start]。
            cost: float — 路径总代价。路径长度 < 2 时为 0.0。
    """
    ndim = obstacle_map.ndim
    if ndim not in (2, 3):
        raise ValueError(f"obstacle_map 必须是 2D 或 3D 数组，当前维度: {ndim}")
    if obstacle_map.shape != cost_map.shape:
        raise ValueError(
            f"obstacle_map 形状 {obstacle_map.shape} 与 cost_map 形状 {cost_map.shape} 不匹配")
    if len(start) != ndim or len(end) != ndim:
        raise ValueError(
            f"坐标维度必须与数组维度 ({ndim}D) 匹配，"
            f"start={start}, end={end}")

    # 类型标准化
    obs_u8 = np.ascontiguousarray(obstacle_map, dtype=np.uint8)
    cost_f64 = np.ascontiguousarray(cost_map, dtype=np.float64)

    if ndim == 2:
        if _USE_CYTHON_GENERAL:
            return _cython_general_2d(obs_u8, cost_f64, start, end)
        else:
            return _general_astar_python_2d(obs_u8, cost_f64, start, end)
    else:
        if _USE_CYTHON_GENERAL:
            return _cython_general_3d(obs_u8, cost_f64, start, end)
        else:
            return _general_astar_python_3d(obs_u8, cost_f64, start, end)