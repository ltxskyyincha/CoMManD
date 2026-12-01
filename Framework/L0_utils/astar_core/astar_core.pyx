# astar_core.pyx
# cython: boundscheck=False, wraparound=False, cdivision=True
#
# 性能优化汇总:
#   1. Cython + nogil
#   2. 间接四叉堆: swap 只移 2 个 int (f + node_idx)
#   3. 全整数: cost_map uint8, g_score int32
#   4. 线程级预分配 buffer + 版本戳
#   5. 2D 专用: 连续内存切片 + flat 方向偏移预计算

import numpy as np
import threading
cimport numpy as cnp
from libc.stdlib cimport malloc, free, realloc
from libc.string cimport memset


# ================================================================
#  节点池 + 间接四叉堆
# ================================================================

cdef struct NodePool:
    int* g
    int* flat
    int* x
    int* y
    int* z        # 3D 使用，2D 不写
    int  size
    int  capacity

cdef struct Heap4:
    int* f        # f 值（内联，供比较）
    int* ni       # 节点池索引
    int  size
    int  capacity


# ---- 节点池操作 ----

cdef void _pool_init(NodePool* p, int capacity) noexcept nogil:
    p.g    = <int*>malloc(capacity * sizeof(int))
    p.flat = <int*>malloc(capacity * sizeof(int))
    p.x    = <int*>malloc(capacity * sizeof(int))
    p.y    = <int*>malloc(capacity * sizeof(int))
    p.z    = <int*>malloc(capacity * sizeof(int))
    p.size = 0
    p.capacity = capacity

cdef void _pool_grow(NodePool* p) noexcept nogil:
    cdef int nc = p.capacity * 2
    p.g    = <int*>realloc(p.g,    nc * sizeof(int))
    p.flat = <int*>realloc(p.flat, nc * sizeof(int))
    p.x    = <int*>realloc(p.x,    nc * sizeof(int))
    p.y    = <int*>realloc(p.y,    nc * sizeof(int))
    p.z    = <int*>realloc(p.z,    nc * sizeof(int))
    p.capacity = nc

cdef inline int _pool_add_2d(NodePool* p, int g, int flat, int x, int y) noexcept nogil:
    if p.size >= p.capacity:
        _pool_grow(p)
    cdef int k = p.size
    p.g[k] = g
    p.flat[k] = flat
    p.x[k] = x
    p.y[k] = y
    p.size += 1
    return k

cdef inline int _pool_add_3d(NodePool* p, int g, int flat, int x, int y, int z) noexcept nogil:
    if p.size >= p.capacity:
        _pool_grow(p)
    cdef int k = p.size
    p.g[k] = g
    p.flat[k] = flat
    p.x[k] = x
    p.y[k] = y
    p.z[k] = z
    p.size += 1
    return k

cdef void _pool_free(NodePool* p) noexcept nogil:
    free(p.g)
    free(p.flat)
    free(p.x)
    free(p.y)
    free(p.z)


# ---- 间接四叉堆操作 ----

cdef void _heap_init(Heap4* h, int capacity) noexcept nogil:
    h.f  = <int*>malloc(capacity * sizeof(int))
    h.ni = <int*>malloc(capacity * sizeof(int))
    h.size = 0
    h.capacity = capacity

cdef void _heap_grow(Heap4* h) noexcept nogil:
    cdef int nc = h.capacity * 2
    h.f  = <int*>realloc(h.f,  nc * sizeof(int))
    h.ni = <int*>realloc(h.ni, nc * sizeof(int))
    h.capacity = nc

cdef inline void _heap_push(Heap4* h, int f, int node_idx) noexcept nogil:
    """push: 只存 f 和节点池索引"""
    cdef int i, parent, tf, tn
    if h.size >= h.capacity:
        _heap_grow(h)
    i = h.size
    h.f[i] = f
    h.ni[i] = node_idx
    h.size += 1
    # 上浮: swap 只移动 2 个 int
    while i > 0:
        parent = (i - 1) / 4
        if h.f[i] < h.f[parent]:
            tf = h.f[i]; h.f[i] = h.f[parent]; h.f[parent] = tf
            tn = h.ni[i]; h.ni[i] = h.ni[parent]; h.ni[parent] = tn
            i = parent
        else:
            break

cdef inline void _heap_pop(Heap4* h, int* out_f, int* out_ni) noexcept nogil:
    """pop: 返回 f 和节点池索引"""
    cdef int i, first_child, last_child, smallest, c, tf, tn
    out_f[0] = h.f[0]
    out_ni[0] = h.ni[0]
    h.size -= 1
    if h.size > 0:
        h.f[0] = h.f[h.size]
        h.ni[0] = h.ni[h.size]
        # 下沉
        i = 0
        while True:
            first_child = 4 * i + 1
            if first_child >= h.size:
                break
            last_child = first_child + 4
            if last_child > h.size:
                last_child = h.size
            smallest = i
            for c in range(first_child, last_child):
                if h.f[c] < h.f[smallest]:
                    smallest = c
            if smallest != i:
                tf = h.f[i]; h.f[i] = h.f[smallest]; h.f[smallest] = tf
                tn = h.ni[i]; h.ni[i] = h.ni[smallest]; h.ni[smallest] = tn
                i = smallest
            else:
                break

cdef void _heap_free(Heap4* h) noexcept nogil:
    free(h.f)
    free(h.ni)


# ================================================================
#  工作缓冲区
# ================================================================

cdef struct WorkBuffer:
    int*     g_score
    int*     first_step
    int*     g_ver
    int*     vis
    Heap4    heap
    NodePool pool
    int      sid
    int      total

cdef WorkBuffer* _alloc_buffer(int total) noexcept:
    cdef WorkBuffer* b = <WorkBuffer*>malloc(sizeof(WorkBuffer))
    b.g_score    = <int*>malloc(total * sizeof(int))
    b.first_step = <int*>malloc(total * sizeof(int))
    b.g_ver      = <int*>malloc(total * sizeof(int))
    b.vis        = <int*>malloc(total * sizeof(int))
    memset(b.g_ver, 0, total * sizeof(int))
    memset(b.vis,   0, total * sizeof(int))
    _heap_init(&b.heap, 256)
    _pool_init(&b.pool, 256)
    b.sid   = 0
    b.total = total
    return b

cdef void _free_buffer(WorkBuffer* b) noexcept:
    if b != NULL:
        free(b.g_score)
        free(b.first_step)
        free(b.g_ver)
        free(b.vis)
        _heap_free(&b.heap)
        _pool_free(&b.pool)
        free(b)

_buf_pool = {}

cdef WorkBuffer* _get_thread_buffer(int total):
    cdef unsigned long long ptr
    cdef WorkBuffer* buf
    tid = threading.get_ident()
    if tid in _buf_pool:
        ptr = _buf_pool[tid]
        buf = <WorkBuffer*>ptr
        if buf.total >= total:
            return buf
        _free_buffer(buf)
    buf = _alloc_buffer(total)
    _buf_pool[tid] = <unsigned long long>buf
    return buf

def cleanup_buffers():
    cdef WorkBuffer* buf
    for tid, ptr in _buf_pool.items():
        buf = <WorkBuffer*><unsigned long long>ptr
        _free_buffer(buf)
    _buf_pool.clear()

cdef inline void _new_search(WorkBuffer* buf) noexcept nogil:
    buf.sid += 1
    if buf.sid >= 2000000000:
        memset(buf.g_ver, 0, buf.total * sizeof(int))
        memset(buf.vis,   0, buf.total * sizeof(int))
        buf.sid = 1
    buf.heap.size = 0
    buf.pool.size = 0


# ================================================================
#  2D A*（连续内存 + flat 偏移）
# ================================================================

cdef (int, int) _astar_2d_nogil(
    const unsigned char* passable_2d,
    const unsigned char* cost_map_2d,
    int dx_max, int dy_max,
    int sx, int sy,
    int ex, int ey,
    WorkBuffer* buf,
) noexcept nogil:
    cdef int stride = dy_max
    cdef int start_flat = sx * stride + sy
    cdef int end_flat   = ex * stride + ey

    # flat 方向偏移预计算
    cdef int dir_flat[4]
    cdef int dir_dx[4]
    cdef int dir_dy[4]
    dir_flat[0] = stride;  dir_dx[0] = 1;  dir_dy[0] = 0
    dir_flat[1] = -stride; dir_dx[1] = -1; dir_dy[1] = 0
    dir_flat[2] = 1;       dir_dx[2] = 0;  dir_dy[2] = 1
    dir_flat[3] = -1;      dir_dx[3] = 0;  dir_dy[3] = -1

    cdef int sid = buf.sid
    cdef int*  g_score    = buf.g_score
    cdef int*  first_step = buf.first_step
    cdef int*  g_ver      = buf.g_ver
    cdef int*  vis        = buf.vis
    cdef Heap4* heap      = &buf.heap
    cdef NodePool* pool   = &buf.pool

    cdef int pop_f, pop_ni, pop_flat, cx, cy
    cdef int nx, ny, n_flat
    cdef int tentative_g, f_new
    cdef int dir_idx, ni
    cdef int result_dir = -1
    cdef int result_cost = 0

    if start_flat == end_flat:
        return (-1, 0)

    g_score[start_flat] = 0
    first_step[start_flat] = -1
    g_ver[start_flat] = sid

    ni = _pool_add_2d(pool, 0, start_flat, sx, sy)
    _heap_push(heap, abs(sx - ex) + abs(sy - ey), ni)

    while heap.size > 0:
        _heap_pop(heap, &pop_f, &pop_ni)
        pop_flat = pool.flat[pop_ni]
        cx = pool.x[pop_ni]
        cy = pool.y[pop_ni]

        if vis[pop_flat] == sid:
            continue
        vis[pop_flat] = sid

        if pop_flat == end_flat:
            result_dir = first_step[pop_flat]
            result_cost = g_score[pop_flat]
            break

        for dir_idx in range(4):
            nx = cx + dir_dx[dir_idx]
            ny = cy + dir_dy[dir_idx]

            if nx < 0 or nx >= dx_max or ny < 0 or ny >= dy_max:
                continue

            n_flat = pop_flat + dir_flat[dir_idx]

            if vis[n_flat] == sid:
                continue

            if not passable_2d[n_flat]:
                if n_flat != start_flat and n_flat != end_flat:
                    continue

            tentative_g = g_score[pop_flat] + <int>cost_map_2d[n_flat]

            if g_ver[n_flat] != sid or tentative_g < g_score[n_flat]:
                g_score[n_flat] = tentative_g
                g_ver[n_flat] = sid
                if pop_flat == start_flat:
                    first_step[n_flat] = dir_idx
                else:
                    first_step[n_flat] = first_step[pop_flat]
                f_new = tentative_g + abs(nx - ex) + abs(ny - ey)
                ni = _pool_add_2d(pool, tentative_g, n_flat, nx, ny)
                _heap_push(heap, f_new, ni)

    return (result_dir, result_cost)


# ================================================================
#  2D 靠近搜索（连续内存 + flat 偏移）
# ================================================================

cdef (int, int) _approach_2d_nogil(
    const unsigned char* passable_2d,
    const unsigned char* cost_map_2d,
    int dx_max, int dy_max,
    int sx, int sy,
    int tx, int ty,
    int max_cost, int use_max_cost,
    WorkBuffer* buf,
) noexcept nogil:
    cdef int stride = dy_max
    cdef int start_flat = sx * stride + sy

    cdef int dir_flat[4]
    cdef int dir_dx[4]
    cdef int dir_dy[4]
    dir_flat[0] = stride;  dir_dx[0] = 1;  dir_dy[0] = 0
    dir_flat[1] = -stride; dir_dx[1] = -1; dir_dy[1] = 0
    dir_flat[2] = 1;       dir_dx[2] = 0;  dir_dy[2] = 1
    dir_flat[3] = -1;      dir_dx[3] = 0;  dir_dy[3] = -1

    cdef int sid = buf.sid
    cdef int*  g_score    = buf.g_score
    cdef int*  first_step = buf.first_step
    cdef int*  g_ver      = buf.g_ver
    cdef int*  vis        = buf.vis
    cdef Heap4* heap      = &buf.heap
    cdef NodePool* pool   = &buf.pool

    cdef int pop_f, pop_ni, pop_flat, cx, cy
    cdef int nx, ny, n_flat
    cdef int tentative_g, f_new
    cdef int dir_idx, ni
    cdef int current_h, start_h
    cdef int best_flat = start_flat
    cdef int best_h
    cdef int result_dir = -1
    cdef int result_cost = 0

    start_h = abs(sx - tx) + abs(sy - ty)
    if start_h <= 1:
        return (-1, 0)
    best_h = start_h

    g_score[start_flat] = 0
    first_step[start_flat] = -1
    g_ver[start_flat] = sid

    ni = _pool_add_2d(pool, 0, start_flat, sx, sy)
    _heap_push(heap, start_h, ni)

    while heap.size > 0:
        _heap_pop(heap, &pop_f, &pop_ni)
        pop_flat = pool.flat[pop_ni]
        cx = pool.x[pop_ni]
        cy = pool.y[pop_ni]

        if vis[pop_flat] == sid:
            continue
        vis[pop_flat] = sid

        current_h = abs(cx - tx) + abs(cy - ty)
        if current_h < best_h:
            best_h = current_h
            best_flat = pop_flat

        if current_h <= 1:
            result_dir = first_step[pop_flat]
            result_cost = g_score[pop_flat]
            break

        if use_max_cost and g_score[pop_flat] > max_cost:
            continue

        for dir_idx in range(4):
            nx = cx + dir_dx[dir_idx]
            ny = cy + dir_dy[dir_idx]

            if nx < 0 or nx >= dx_max or ny < 0 or ny >= dy_max:
                continue

            n_flat = pop_flat + dir_flat[dir_idx]

            if vis[n_flat] == sid:
                continue
            if not passable_2d[n_flat]:
                continue

            tentative_g = g_score[pop_flat] + <int>cost_map_2d[n_flat]

            if g_ver[n_flat] != sid or tentative_g < g_score[n_flat]:
                g_score[n_flat] = tentative_g
                g_ver[n_flat] = sid
                if pop_flat == start_flat:
                    first_step[n_flat] = dir_idx
                else:
                    first_step[n_flat] = first_step[pop_flat]
                f_new = tentative_g + abs(nx - tx) + abs(ny - ty)
                ni = _pool_add_2d(pool, tentative_g, n_flat, nx, ny)
                _heap_push(heap, f_new, ni)

    if result_dir == -1 and best_flat != start_flat:
        result_dir = first_step[best_flat]
        result_cost = g_score[best_flat]

    return (result_dir, result_cost)


# ================================================================
#  3D A*（间接堆 + flat 偏移预计算）
# ================================================================

cdef (int, int) _astar_3d_nogil(
    const unsigned char* passable,
    const unsigned char* cost_map,
    int dx_max, int dy_max, int dz_max,
    int sx, int sy, int sz,
    int ex, int ey, int ez,
    WorkBuffer* buf,
) noexcept nogil:
    cdef int stride_x = dy_max * dz_max
    cdef int stride_y = dz_max
    cdef int start_flat = sx * stride_x + sy * stride_y + sz
    cdef int end_flat   = ex * stride_x + ey * stride_y + ez

    # flat 方向偏移预计算
    cdef int dir_flat[6]
    cdef int ddx[6]
    cdef int ddy[6]
    cdef int ddz[6]
    ddx[0]=1;  ddy[0]=0;  ddz[0]=0;  dir_flat[0] = stride_x
    ddx[1]=-1; ddy[1]=0;  ddz[1]=0;  dir_flat[1] = -stride_x
    ddx[2]=0;  ddy[2]=1;  ddz[2]=0;  dir_flat[2] = stride_y
    ddx[3]=0;  ddy[3]=-1; ddz[3]=0;  dir_flat[3] = -stride_y
    ddx[4]=0;  ddy[4]=0;  ddz[4]=1;  dir_flat[4] = 1
    ddx[5]=0;  ddy[5]=0;  ddz[5]=-1; dir_flat[5] = -1

    cdef int sid = buf.sid
    cdef int*  g_score    = buf.g_score
    cdef int*  first_step = buf.first_step
    cdef int*  g_ver      = buf.g_ver
    cdef int*  vis        = buf.vis
    cdef Heap4* heap      = &buf.heap
    cdef NodePool* pool   = &buf.pool

    cdef int pop_f, pop_ni, pop_flat, cx, cy, cz
    cdef int nx, ny, nz, n_flat
    cdef int tentative_g, f_new
    cdef int dir_idx, ni
    cdef int result_dir = -1
    cdef int result_cost = 0

    if start_flat == end_flat:
        return (-1, 0)

    g_score[start_flat] = 0
    first_step[start_flat] = -1
    g_ver[start_flat] = sid

    ni = _pool_add_3d(pool, 0, start_flat, sx, sy, sz)
    _heap_push(heap, abs(sx - ex) + abs(sy - ey) + abs(sz - ez), ni)

    while heap.size > 0:
        _heap_pop(heap, &pop_f, &pop_ni)
        pop_flat = pool.flat[pop_ni]
        cx = pool.x[pop_ni]
        cy = pool.y[pop_ni]
        cz = pool.z[pop_ni]

        if vis[pop_flat] == sid:
            continue
        vis[pop_flat] = sid

        if pop_flat == end_flat:
            result_dir = first_step[pop_flat]
            result_cost = g_score[pop_flat]
            break

        for dir_idx in range(6):
            nx = cx + ddx[dir_idx]
            ny = cy + ddy[dir_idx]
            nz = cz + ddz[dir_idx]

            if nx < 0 or nx >= dx_max or ny < 0 or ny >= dy_max or nz < 0 or nz >= dz_max:
                continue

            n_flat = pop_flat + dir_flat[dir_idx]

            if vis[n_flat] == sid:
                continue

            if not passable[n_flat]:
                if n_flat != start_flat and n_flat != end_flat:
                    continue

            tentative_g = g_score[pop_flat] + <int>cost_map[n_flat]

            if g_ver[n_flat] != sid or tentative_g < g_score[n_flat]:
                g_score[n_flat] = tentative_g
                g_ver[n_flat] = sid
                if pop_flat == start_flat:
                    first_step[n_flat] = dir_idx
                else:
                    first_step[n_flat] = first_step[pop_flat]
                f_new = tentative_g + abs(nx - ex) + abs(ny - ey) + abs(nz - ez)
                ni = _pool_add_3d(pool, tentative_g, n_flat, nx, ny, nz)
                _heap_push(heap, f_new, ni)

    return (result_dir, result_cost)


# ================================================================
#  3D 靠近搜索（间接堆 + flat 偏移预计算）
# ================================================================

cdef (int, int) _approach_3d_nogil(
    const unsigned char* passable,
    const unsigned char* cost_map,
    int dx_max, int dy_max, int dz_max,
    int sx, int sy, int sz,
    int tx, int ty, int tz,
    int max_cost, int use_max_cost,
    WorkBuffer* buf,
) noexcept nogil:
    cdef int stride_x = dy_max * dz_max
    cdef int stride_y = dz_max
    cdef int start_flat = sx * stride_x + sy * stride_y + sz

    cdef int dir_flat[6]
    cdef int ddx[6]
    cdef int ddy[6]
    cdef int ddz[6]
    ddx[0]=1;  ddy[0]=0;  ddz[0]=0;  dir_flat[0] = stride_x
    ddx[1]=-1; ddy[1]=0;  ddz[1]=0;  dir_flat[1] = -stride_x
    ddx[2]=0;  ddy[2]=1;  ddz[2]=0;  dir_flat[2] = stride_y
    ddx[3]=0;  ddy[3]=-1; ddz[3]=0;  dir_flat[3] = -stride_y
    ddx[4]=0;  ddy[4]=0;  ddz[4]=1;  dir_flat[4] = 1
    ddx[5]=0;  ddy[5]=0;  ddz[5]=-1; dir_flat[5] = -1

    cdef int sid = buf.sid
    cdef int*  g_score    = buf.g_score
    cdef int*  first_step = buf.first_step
    cdef int*  g_ver      = buf.g_ver
    cdef int*  vis        = buf.vis
    cdef Heap4* heap      = &buf.heap
    cdef NodePool* pool   = &buf.pool

    cdef int pop_f, pop_ni, pop_flat, cx, cy, cz
    cdef int nx, ny, nz, n_flat
    cdef int tentative_g, f_new
    cdef int dir_idx, ni
    cdef int current_h, start_h
    cdef int best_flat = start_flat
    cdef int best_h
    cdef int result_dir = -1
    cdef int result_cost = 0

    start_h = abs(sx - tx) + abs(sy - ty) + abs(sz - tz)
    if start_h <= 1:
        return (-1, 0)
    best_h = start_h

    g_score[start_flat] = 0
    first_step[start_flat] = -1
    g_ver[start_flat] = sid

    ni = _pool_add_3d(pool, 0, start_flat, sx, sy, sz)
    _heap_push(heap, start_h, ni)

    while heap.size > 0:
        _heap_pop(heap, &pop_f, &pop_ni)
        pop_flat = pool.flat[pop_ni]
        cx = pool.x[pop_ni]
        cy = pool.y[pop_ni]
        cz = pool.z[pop_ni]

        if vis[pop_flat] == sid:
            continue
        vis[pop_flat] = sid

        current_h = abs(cx - tx) + abs(cy - ty) + abs(cz - tz)
        if current_h < best_h:
            best_h = current_h
            best_flat = pop_flat

        if current_h <= 1:
            result_dir = first_step[pop_flat]
            result_cost = g_score[pop_flat]
            break

        if use_max_cost and g_score[pop_flat] > max_cost:
            continue

        for dir_idx in range(6):
            nx = cx + ddx[dir_idx]
            ny = cy + ddy[dir_idx]
            nz = cz + ddz[dir_idx]

            if nx < 0 or nx >= dx_max or ny < 0 or ny >= dy_max or nz < 0 or nz >= dz_max:
                continue

            n_flat = pop_flat + dir_flat[dir_idx]

            if vis[n_flat] == sid:
                continue
            if not passable[n_flat]:
                continue

            tentative_g = g_score[pop_flat] + <int>cost_map[n_flat]

            if g_ver[n_flat] != sid or tentative_g < g_score[n_flat]:
                g_score[n_flat] = tentative_g
                g_ver[n_flat] = sid
                if pop_flat == start_flat:
                    first_step[n_flat] = dir_idx
                else:
                    first_step[n_flat] = first_step[pop_flat]
                f_new = tentative_g + abs(nx - tx) + abs(ny - ty) + abs(nz - tz)
                ni = _pool_add_3d(pool, tentative_g, n_flat, nx, ny, nz)
                _heap_push(heap, f_new, ni)

    if result_dir == -1 and best_flat != start_flat:
        result_dir = first_step[best_flat]
        result_cost = g_score[best_flat]

    return (result_dir, result_cost)


# ================================================================
#  Python 入口
# ================================================================

_DIRS_2D = [(1,0,0), (-1,0,0), (0,1,0), (0,-1,0)]
_DIRS_3D = [(1,0,0), (-1,0,0), (0,1,0), (0,-1,0), (0,0,1), (0,0,-1)]


def a_star_pathfind_2d(
    cnp.ndarray[cnp.uint8_t, ndim=2] passable_2d,
    cnp.ndarray[cnp.uint8_t, ndim=2] cost_map_2d,
    tuple start, tuple end,
):
    cdef int dx_max = passable_2d.shape[0]
    cdef int dy_max = passable_2d.shape[1]
    cdef int total = dx_max * dy_max
    cdef unsigned char* p_ptr = <unsigned char*>passable_2d.data
    cdef unsigned char* c_ptr = <unsigned char*>cost_map_2d.data
    cdef int sx = <int>start[0]
    cdef int sy = <int>start[1]
    cdef int ex = <int>end[0]
    cdef int ey = <int>end[1]
    cdef int dir_idx, path_cost
    cdef WorkBuffer* buf = _get_thread_buffer(total)

    with nogil:
        _new_search(buf)
        dir_idx, path_cost = _astar_2d_nogil(
            p_ptr, c_ptr, dx_max, dy_max,
            sx, sy, ex, ey, buf)

    if dir_idx == -1:
        return ((0, 0, 0), 0.0)
    return (_DIRS_2D[dir_idx], <float>path_cost)


def a_star_pathfind_3d(
    cnp.ndarray[cnp.uint8_t, ndim=3] passable,
    cnp.ndarray[cnp.uint8_t, ndim=3] cost_map,
    tuple start, tuple end,
):
    cdef int dx_max = passable.shape[0]
    cdef int dy_max = passable.shape[1]
    cdef int dz_max = passable.shape[2]
    cdef int total = dx_max * dy_max * dz_max
    cdef unsigned char* p_ptr = <unsigned char*>passable.data
    cdef unsigned char* c_ptr = <unsigned char*>cost_map.data
    cdef int sx = <int>start[0]
    cdef int sy = <int>start[1]
    cdef int sz = <int>start[2]
    cdef int ex = <int>end[0]
    cdef int ey = <int>end[1]
    cdef int ez = <int>end[2]
    cdef int dir_idx, path_cost
    cdef WorkBuffer* buf = _get_thread_buffer(total)

    with nogil:
        _new_search(buf)
        dir_idx, path_cost = _astar_3d_nogil(
            p_ptr, c_ptr, dx_max, dy_max, dz_max,
            sx, sy, sz, ex, ey, ez, buf)

    if dir_idx == -1:
        return ((0, 0, 0), 0.0)
    return (_DIRS_3D[dir_idx], <float>path_cost)


def find_nearest_reachable_2d(
    cnp.ndarray[cnp.uint8_t, ndim=2] passable_2d,
    cnp.ndarray[cnp.uint8_t, ndim=2] cost_map_2d,
    tuple start, tuple target,
    object max_cost = None,
):
    cdef int dx_max = passable_2d.shape[0]
    cdef int dy_max = passable_2d.shape[1]
    cdef int total = dx_max * dy_max
    cdef unsigned char* p_ptr = <unsigned char*>passable_2d.data
    cdef unsigned char* c_ptr = <unsigned char*>cost_map_2d.data
    cdef int sx = <int>start[0]
    cdef int sy = <int>start[1]
    cdef int tx = <int>target[0]
    cdef int ty = <int>target[1]
    cdef int c_max_cost = 0
    cdef int c_use_max_cost = 0
    cdef int dir_idx, path_cost
    cdef WorkBuffer* buf

    if max_cost is not None:
        c_max_cost = <int>max_cost
        c_use_max_cost = 1

    buf = _get_thread_buffer(total)

    with nogil:
        _new_search(buf)
        dir_idx, path_cost = _approach_2d_nogil(
            p_ptr, c_ptr, dx_max, dy_max,
            sx, sy, tx, ty,
            c_max_cost, c_use_max_cost, buf)

    if dir_idx == -1:
        return ((0, 0, 0), 0.0)
    return (_DIRS_2D[dir_idx], <float>path_cost)


def find_nearest_reachable_3d(
    cnp.ndarray[cnp.uint8_t, ndim=3] passable,
    cnp.ndarray[cnp.uint8_t, ndim=3] cost_map,
    tuple start, tuple target,
    object max_cost = None,
):
    cdef int dx_max = passable.shape[0]
    cdef int dy_max = passable.shape[1]
    cdef int dz_max = passable.shape[2]
    cdef int total = dx_max * dy_max * dz_max
    cdef unsigned char* p_ptr = <unsigned char*>passable.data
    cdef unsigned char* c_ptr = <unsigned char*>cost_map.data
    cdef int sx = <int>start[0]
    cdef int sy = <int>start[1]
    cdef int sz = <int>start[2]
    cdef int tx = <int>target[0]
    cdef int ty = <int>target[1]
    cdef int tz = <int>target[2]
    cdef int c_max_cost = 0
    cdef int c_use_max_cost = 0
    cdef int dir_idx, path_cost
    cdef WorkBuffer* buf

    if max_cost is not None:
        c_max_cost = <int>max_cost
        c_use_max_cost = 1

    buf = _get_thread_buffer(total)

    with nogil:
        _new_search(buf)
        dir_idx, path_cost = _approach_3d_nogil(
            p_ptr, c_ptr, dx_max, dy_max, dz_max,
            sx, sy, sz, tx, ty, tz,
            c_max_cost, c_use_max_cost, buf)

    if dir_idx == -1:
        return ((0, 0, 0), 0.0)
    return (_DIRS_3D[dir_idx], <float>path_cost)



# ================================================================
#  以下代码追加到 astar_core.pyx 末尾
# ================================================================

# ================================================================
#  Double-precision 四叉堆（通用 A* 使用浮点代价）
# ================================================================

cdef struct DHeap4:
    double* f
    int*    ni
    int     size
    int     capacity

cdef void _dheap_init(DHeap4* h, int capacity) noexcept nogil:
    h.f  = <double*>malloc(capacity * sizeof(double))
    h.ni = <int*>malloc(capacity * sizeof(int))
    h.size = 0
    h.capacity = capacity

cdef void _dheap_grow(DHeap4* h) noexcept nogil:
    cdef int nc = h.capacity * 2
    h.f  = <double*>realloc(h.f,  nc * sizeof(double))
    h.ni = <int*>realloc(h.ni, nc * sizeof(int))
    h.capacity = nc

cdef inline void _dheap_push(DHeap4* h, double f, int node_idx) noexcept nogil:
    cdef int i, parent
    cdef double tf
    cdef int tn
    if h.size >= h.capacity:
        _dheap_grow(h)
    i = h.size
    h.f[i] = f
    h.ni[i] = node_idx
    h.size += 1
    while i > 0:
        parent = (i - 1) / 4
        if h.f[i] < h.f[parent]:
            tf = h.f[i]; h.f[i] = h.f[parent]; h.f[parent] = tf
            tn = h.ni[i]; h.ni[i] = h.ni[parent]; h.ni[parent] = tn
            i = parent
        else:
            break

cdef inline void _dheap_pop(DHeap4* h, double* out_f, int* out_ni) noexcept nogil:
    cdef int i, first_child, last_child, smallest, c
    cdef double tf
    cdef int tn
    out_f[0] = h.f[0]
    out_ni[0] = h.ni[0]
    h.size -= 1
    if h.size > 0:
        h.f[0] = h.f[h.size]
        h.ni[0] = h.ni[h.size]
        i = 0
        while True:
            first_child = 4 * i + 1
            if first_child >= h.size:
                break
            last_child = first_child + 4
            if last_child > h.size:
                last_child = h.size
            smallest = i
            for c in range(first_child, last_child):
                if h.f[c] < h.f[smallest]:
                    smallest = c
            if smallest != i:
                tf = h.f[i]; h.f[i] = h.f[smallest]; h.f[smallest] = tf
                tn = h.ni[i]; h.ni[i] = h.ni[smallest]; h.ni[smallest] = tn
                i = smallest
            else:
                break

cdef void _dheap_free(DHeap4* h) noexcept nogil:
    free(h.f)
    free(h.ni)


# ================================================================
#  通用 A* 工作缓冲区（double g_score + int parent）
# ================================================================

cdef struct GenBuffer:
    double*  g_score
    int*     parent_flat    # 父节点 flat 索引，用于路径重建
    int*     g_ver
    int*     vis
    DHeap4   heap
    NodePool pool
    int      sid
    int      total

cdef GenBuffer* _gen_alloc_buffer(int total) noexcept:
    cdef GenBuffer* b = <GenBuffer*>malloc(sizeof(GenBuffer))
    b.g_score     = <double*>malloc(total * sizeof(double))
    b.parent_flat = <int*>malloc(total * sizeof(int))
    b.g_ver       = <int*>malloc(total * sizeof(int))
    b.vis         = <int*>malloc(total * sizeof(int))
    memset(b.g_ver, 0, total * sizeof(int))
    memset(b.vis,   0, total * sizeof(int))
    _dheap_init(&b.heap, 256)
    _pool_init(&b.pool, 256)
    b.sid   = 0
    b.total = total
    return b

cdef void _gen_free_buffer(GenBuffer* b) noexcept:
    if b != NULL:
        free(b.g_score)
        free(b.parent_flat)
        free(b.g_ver)
        free(b.vis)
        _dheap_free(&b.heap)
        _pool_free(&b.pool)
        free(b)

_gen_buf_pool = {}

cdef GenBuffer* _get_gen_thread_buffer(int total):
    cdef unsigned long long ptr
    cdef GenBuffer* buf
    tid = threading.get_ident()
    key = (tid, 1)
    if key in _gen_buf_pool:
        ptr = _gen_buf_pool[key]
        buf = <GenBuffer*>ptr
        if buf.total >= total:
            return buf
        _gen_free_buffer(buf)
    buf = _gen_alloc_buffer(total)
    _gen_buf_pool[key] = <unsigned long long>buf
    return buf

cdef inline void _gen_new_search(GenBuffer* buf) noexcept nogil:
    buf.sid += 1
    if buf.sid >= 2000000000:
        memset(buf.g_ver, 0, buf.total * sizeof(int))
        memset(buf.vis,   0, buf.total * sizeof(int))
        buf.sid = 1
    buf.heap.size = 0
    buf.pool.size = 0


# ================================================================
#  通用 2D A*（nogil，完整路径重建）
# ================================================================

cdef int _general_astar_2d_nogil(
    const unsigned char* obstacle_2d,
    const double* cost_map_2d,
    int dx_max, int dy_max,
    int sx, int sy,
    int ex, int ey,
    GenBuffer* buf,
) noexcept nogil:
    """返回 1=找到路径, 0=未找到。
    路径代价在 buf.g_score[end_flat]，父链在 buf.parent_flat[]。"""
    cdef int stride = dy_max
    cdef int start_flat = sx * stride + sy
    cdef int end_flat   = ex * stride + ey

    cdef int dir_flat[4]
    cdef int dir_dx[4]
    cdef int dir_dy[4]
    dir_flat[0] = stride;  dir_dx[0] = 1;  dir_dy[0] = 0
    dir_flat[1] = -stride; dir_dx[1] = -1; dir_dy[1] = 0
    dir_flat[2] = 1;       dir_dx[2] = 0;  dir_dy[2] = 1
    dir_flat[3] = -1;      dir_dx[3] = 0;  dir_dy[3] = -1

    cdef int sid = buf.sid
    cdef double* g_score    = buf.g_score
    cdef int*    parent_flat = buf.parent_flat
    cdef int*    g_ver      = buf.g_ver
    cdef int*    vis        = buf.vis
    cdef DHeap4* heap       = &buf.heap
    cdef NodePool* pool     = &buf.pool

    cdef double pop_f, tentative_g, f_new
    cdef int pop_ni, pop_flat, cx, cy
    cdef int nx, ny, n_flat, dir_idx, ni

    g_score[start_flat] = 0.0
    parent_flat[start_flat] = -1
    g_ver[start_flat] = sid

    ni = _pool_add_2d(pool, 0, start_flat, sx, sy)
    _dheap_push(heap, <double>(abs(sx - ex) + abs(sy - ey)), ni)

    while heap.size > 0:
        _dheap_pop(heap, &pop_f, &pop_ni)
        pop_flat = pool.flat[pop_ni]
        cx = pool.x[pop_ni]
        cy = pool.y[pop_ni]

        if vis[pop_flat] == sid:
            continue
        vis[pop_flat] = sid

        if pop_flat == end_flat:
            return 1

        for dir_idx in range(4):
            nx = cx + dir_dx[dir_idx]
            ny = cy + dir_dy[dir_idx]
            if nx < 0 or nx >= dx_max or ny < 0 or ny >= dy_max:
                continue
            n_flat = pop_flat + dir_flat[dir_idx]
            if vis[n_flat] == sid:
                continue
            if obstacle_2d[n_flat]:
                continue
            tentative_g = g_score[pop_flat] + cost_map_2d[n_flat]
            if g_ver[n_flat] != sid or tentative_g < g_score[n_flat]:
                g_score[n_flat] = tentative_g
                parent_flat[n_flat] = pop_flat
                g_ver[n_flat] = sid
                f_new = tentative_g + <double>(abs(nx - ex) + abs(ny - ey))
                ni = _pool_add_2d(pool, 0, n_flat, nx, ny)
                _dheap_push(heap, f_new, ni)

    return 0


# ================================================================
#  通用 3D A*（nogil，完整路径重建）
# ================================================================

cdef int _general_astar_3d_nogil(
    const unsigned char* obstacle,
    const double* cost_map,
    int dx_max, int dy_max, int dz_max,
    int sx, int sy, int sz,
    int ex, int ey, int ez,
    GenBuffer* buf,
) noexcept nogil:
    cdef int stride_x = dy_max * dz_max
    cdef int stride_y = dz_max
    cdef int start_flat = sx * stride_x + sy * stride_y + sz
    cdef int end_flat   = ex * stride_x + ey * stride_y + ez

    cdef int dir_flat[6]
    cdef int ddx[6]
    cdef int ddy[6]
    cdef int ddz[6]
    ddx[0]=1;  ddy[0]=0;  ddz[0]=0;  dir_flat[0] = stride_x
    ddx[1]=-1; ddy[1]=0;  ddz[1]=0;  dir_flat[1] = -stride_x
    ddx[2]=0;  ddy[2]=1;  ddz[2]=0;  dir_flat[2] = stride_y
    ddx[3]=0;  ddy[3]=-1; ddz[3]=0;  dir_flat[3] = -stride_y
    ddx[4]=0;  ddy[4]=0;  ddz[4]=1;  dir_flat[4] = 1
    ddx[5]=0;  ddy[5]=0;  ddz[5]=-1; dir_flat[5] = -1

    cdef int sid = buf.sid
    cdef double* g_score    = buf.g_score
    cdef int*    parent_flat = buf.parent_flat
    cdef int*    g_ver      = buf.g_ver
    cdef int*    vis        = buf.vis
    cdef DHeap4* heap       = &buf.heap
    cdef NodePool* pool     = &buf.pool

    cdef double pop_f, tentative_g, f_new
    cdef int pop_ni, pop_flat, cx, cy, cz
    cdef int nx, ny, nz, n_flat, dir_idx, ni

    g_score[start_flat] = 0.0
    parent_flat[start_flat] = -1
    g_ver[start_flat] = sid

    ni = _pool_add_3d(pool, 0, start_flat, sx, sy, sz)
    _dheap_push(heap, <double>(abs(sx - ex) + abs(sy - ey) + abs(sz - ez)), ni)

    while heap.size > 0:
        _dheap_pop(heap, &pop_f, &pop_ni)
        pop_flat = pool.flat[pop_ni]
        cx = pool.x[pop_ni]
        cy = pool.y[pop_ni]
        cz = pool.z[pop_ni]

        if vis[pop_flat] == sid:
            continue
        vis[pop_flat] = sid

        if pop_flat == end_flat:
            return 1

        for dir_idx in range(6):
            nx = cx + ddx[dir_idx]
            ny = cy + ddy[dir_idx]
            nz = cz + ddz[dir_idx]
            if nx < 0 or nx >= dx_max or ny < 0 or ny >= dy_max or nz < 0 or nz >= dz_max:
                continue
            n_flat = pop_flat + dir_flat[dir_idx]
            if vis[n_flat] == sid:
                continue
            if obstacle[n_flat]:
                continue
            tentative_g = g_score[pop_flat] + cost_map[n_flat]
            if g_ver[n_flat] != sid or tentative_g < g_score[n_flat]:
                g_score[n_flat] = tentative_g
                parent_flat[n_flat] = pop_flat
                g_ver[n_flat] = sid
                f_new = tentative_g + <double>(abs(nx - ex) + abs(ny - ey) + abs(nz - ez))
                ni = _pool_add_3d(pool, 0, n_flat, nx, ny, nz)
                _dheap_push(heap, f_new, ni)

    return 0


# ================================================================
#  通用 A* Python 入口
# ================================================================

def general_astar_2d(
    cnp.ndarray[cnp.uint8_t, ndim=2] obstacle,
    cnp.ndarray[cnp.float64_t, ndim=2] cost_map,
    tuple start, tuple end,
):
    """通用 2D A* 寻路，返回 (路径坐标列表, 总代价)。
    obstacle: uint8, 非零=障碍; cost_map: float64, 移动代价。
    路径包含起点和终点。无路径返回 ([], 0.0)。"""
    cdef int dx_max = obstacle.shape[0]
    cdef int dy_max = obstacle.shape[1]
    cdef int total  = dx_max * dy_max
    cdef unsigned char* o_ptr = <unsigned char*>obstacle.data
    cdef double* c_ptr = <double*>cost_map.data
    cdef int sx = <int>start[0], sy = <int>start[1]
    cdef int ex = <int>end[0],   ey = <int>end[1]
    cdef int found
    cdef GenBuffer* buf

    # 边界检查
    if sx < 0 or sx >= dx_max or sy < 0 or sy >= dy_max:
        return ([], 0.0)
    if ex < 0 or ex >= dx_max or ey < 0 or ey >= dy_max:
        return ([], 0.0)
    # 障碍检查
    if obstacle[sx, sy] or obstacle[ex, ey]:
        return ([], 0.0)
    # 起终点重合
    if sx == ex and sy == ey:
        return ([(sx, sy)], 0.0)

    buf = _get_gen_thread_buffer(total)
    with nogil:
        _gen_new_search(buf)
        found = _general_astar_2d_nogil(
            o_ptr, c_ptr, dx_max, dy_max, sx, sy, ex, ey, buf)

    if not found:
        return ([], 0.0)

    # 路径重建
    cdef int stride = dy_max
    cdef int end_flat = ex * stride + ey
    cdef double total_cost = buf.g_score[end_flat]
    cdef list path = []
    cdef int flat_cur = end_flat
    cdef int px, py

    while flat_cur != -1:
        py = flat_cur % dy_max
        px = flat_cur // dy_max
        path.append((px, py))
        flat_cur = buf.parent_flat[flat_cur]

    path.reverse()
    return (path, total_cost)


def general_astar_3d(
    cnp.ndarray[cnp.uint8_t, ndim=3] obstacle,
    cnp.ndarray[cnp.float64_t, ndim=3] cost_map,
    tuple start, tuple end,
):
    """通用 3D A* 寻路，返回 (路径坐标列表, 总代价)。"""
    cdef int dx_max = obstacle.shape[0]
    cdef int dy_max = obstacle.shape[1]
    cdef int dz_max = obstacle.shape[2]
    cdef int total  = dx_max * dy_max * dz_max
    cdef unsigned char* o_ptr = <unsigned char*>obstacle.data
    cdef double* c_ptr = <double*>cost_map.data
    cdef int sx = <int>start[0], sy = <int>start[1], sz = <int>start[2]
    cdef int ex = <int>end[0],   ey = <int>end[1],   ez = <int>end[2]
    cdef int found
    cdef GenBuffer* buf

    if sx < 0 or sx >= dx_max or sy < 0 or sy >= dy_max or sz < 0 or sz >= dz_max:
        return ([], 0.0)
    if ex < 0 or ex >= dx_max or ey < 0 or ey >= dy_max or ez < 0 or ez >= dz_max:
        return ([], 0.0)
    if obstacle[sx, sy, sz] or obstacle[ex, ey, ez]:
        return ([], 0.0)
    if sx == ex and sy == ey and sz == ez:
        return ([(sx, sy, sz)], 0.0)

    buf = _get_gen_thread_buffer(total)
    with nogil:
        _gen_new_search(buf)
        found = _general_astar_3d_nogil(
            o_ptr, c_ptr, dx_max, dy_max, dz_max,
            sx, sy, sz, ex, ey, ez, buf)

    if not found:
        return ([], 0.0)

    cdef int stride_x = dy_max * dz_max
    cdef int stride_y = dz_max
    cdef int end_flat = ex * stride_x + ey * stride_y + ez
    cdef double total_cost = buf.g_score[end_flat]
    cdef list path = []
    cdef int flat_cur = end_flat
    cdef int px, py, pz, remainder

    while flat_cur != -1:
        pz = flat_cur % dz_max
        remainder = flat_cur // dz_max
        py = remainder % dy_max
        px = remainder // dy_max
        path.append((px, py, pz))
        flat_cur = buf.parent_flat[flat_cur]

    path.reverse()
    return (path, total_cost)
