"""
L5_AgentCommander - 实体管理层

提供比控制器更丰富的实体管理功能，包括：
- 阵营（camp）管理
- 队伍（team）组建和解散
- 实体的详细信息维护
- 基于游戏状态生成可视化俯视图
"""
import os
import math
import numpy as np
from typing import TypedDict, Optional
from PIL import Image, ImageDraw, ImageFont


from Framework.L3_Agent.agent import Agent
from Framework.L4_Controller.controller import Controller


# 1. 先定义最内层字典的结构
class EntityInfo(TypedDict):
    instance: Agent
    id: int
    team: Optional[str]  # team_name_or_None


class _AgentCommander:
    """
    实体管理层
    
    负责：
    1. 维护阵营、队伍、实体的层级结构
    2. 提供丰富的实体信息（阵营、id、队伍归属）
    3. 管理队伍的创建、解散、成员调整
    4. 向控制器发送经过组织的指令
    5. 生成游戏世界的俯视图
    """
    
    # 地形类型常量
    TERRAIN_OBSTACLE = -1
    TERRAIN_LAND = 0
    TERRAIN_WATER = 1
    TERRAIN_SAND = 2
    TERRAIN_WOOD = 3

    def __init__(self, 
                 controller: Controller, 
                 texture_paths: dict, 
                 object_paths: dict,
                 fonts_paths: dict,
                 cell_size: int = 64, 
                 fog_opacity: float = 0.6):
        """
        初始化实体管理器
        
        :param controller: Controller 实例
        :param texture_paths: 包含纹理文件路径的字典
        :param object_paths: 包含物体图像路径的字典（如旗帜）
        :param fonts_paths: 包含字体文件路径的字典
        :param cell_size: 渲染时每个单元格的像素大小
        :param fog_opacity: 迷雾的透明度 (0.0 to 1.0)
        """
        self.controller = controller
        
        # 实体存储：{camp: {entity_name: {'instance': agent, 'id': id, 'team': team_name_or_None}}}
        self.entities: dict[str, dict[str, EntityInfo]] = {}
        
        # 队伍存储：{camp: {team_name: [agent1, agent2, ...]}}
        self.teams: dict[str,dict[str,list[Agent]]] = {}
        
        # 每个阵营的下一个可用 id（用于自增）
        self._next_id = {}
        
        # 任务管理相关
        self.tasks = {}      # {camp: [(task_id, task_str), ...]}
        self.schedule = {}   # {camp: [(task_id, team_name, extra_info), ...]}
        self.commands = {}   # {camp: [(agent_name, command, param), ...]}

        # 观察者字典：{camp: observer}
        self._observers:dict = {}

        # 对话字典
        self.messages = {}

        # 可视化相关
        self.image_info: dict[int, Image.Image] = {}
        self._terrain_cache: Optional[Image.Image] = None  # 地面层缓存
        self._flag_texture_cache = {} # 旗帜缓存
        self.cell_size = cell_size
        self.fog_opacity = fog_opacity
        self.textures = {}
        self._textures_ready = False
        
        # 旗帜相关常量
        self.FLAG_HEIGHT_RATIO = 10        # 旗帜高度 = cell_size * 此系数
        self.FLAG_OFFSET_X_RATIO = -1.4     # 旗帜水平偏移系数（向右为正）
        self.FLAG_OFFSET_Y_RATIO = -9.3    # 旗帜垂直偏移系数（向上为负，使旗杆根部对齐格子）
        self._flag_offset_x = int(self.FLAG_OFFSET_X_RATIO * self.cell_size)
        self._flag_offset_y = int(self.FLAG_OFFSET_Y_RATIO * self.cell_size)
        
        # 旗帜文字绘制相关常量
        self.FLAG_TEXT_AREA_X_RATIO = 0.25   # 文字区域左边界占旗帜宽度的比例
        self.FLAG_TEXT_AREA_Y_RATIO = 0.10   # 文字区域上边界占旗帜高度的比例
        self.FLAG_TEXT_WIDTH_RATIO = 0.55    # 文字区域宽度占旗帜宽度的比例
        self.FLAG_TEXT_HEIGHT_RATIO = 0.3   # 文字区域高度占旗帜高度的比例
        
        # 物体和字体
        self.objects = {}
        self.fonts = {}
        self._objects_ready = False
        
        # 阵营颜色管理
        self.camp_colors = {}
        self._available_colors = [
            (220, 50, 50),    # Red
            (50, 120, 220),   # Blue
            (50, 200, 50),    # Green
            (255, 165, 0),    # Orange
            (128, 0, 128),    # Purple
            (0, 255, 255),    # Cyan
            (255, 255, 0),    # Yellow
            (0, 0, 0),        # Black
            (255, 255, 255),  # White
        ]
        
        # 加载纹理
        self._load_textures(texture_paths)
        
        # 加载物体和字体
        self._load_objects(object_paths)
        self._load_fonts(fonts_paths)
        
        
    def register_event(self, camp):
        pass

    
    def _load_textures(self, texture_paths: dict):
        """加载并预处理所有纹理"""
        all_loaded = True

        def load_and_resize(path):
            nonlocal all_loaded
            if not path or not os.path.exists(path):
                print(f"   ❌ 错误: 纹理文件不存在 -> {path}")
                all_loaded = False
                return None
            try:
                img = Image.open(path).convert('RGBA')
                return img.resize((self.cell_size, self.cell_size), Image.Resampling.LANCZOS)
            except Exception as e:
                print(f"   ❌ 错误: 加载纹理失败 '{path}': {e}")
                all_loaded = False
                return None

        # 加载基础贴图
        self.textures[self.TERRAIN_LAND] = load_and_resize(texture_paths.get('land'))
        self.textures[self.TERRAIN_WATER] = load_and_resize(texture_paths.get('water'))
        self.textures[self.TERRAIN_SAND] = load_and_resize(texture_paths.get('sand'))
        self.textures[self.TERRAIN_WOOD] = load_and_resize(texture_paths.get('wood'))
        self.textures[self.TERRAIN_OBSTACLE] = load_and_resize(texture_paths.get('obstacle'))
        
        # 单独处理迷雾贴图（应用透明度）
        raw_fog = load_and_resize(texture_paths.get('fog'))
        if raw_fog:
            r, g, b, a = raw_fog.split()
            a = a.point(lambda p: int(p * self.fog_opacity))
            self.textures['fog'] = Image.merge('RGBA', (r, g, b, a))
        else:
            self.textures['fog'] = None
        
        self._textures_ready = all_loaded
        if not self._textures_ready:
            print("   ⚠️  警告: 部分纹理加载失败，图像生成功能将不可用。")

    def _load_objects(self, object_paths: dict):
        """加载物体图像（如旗帜），按原始比例缩放"""
        all_loaded = True
        
        # 加载旗帜
        flag_path = object_paths.get('flag')
        if flag_path and os.path.exists(flag_path):
            try:
                flag_img = Image.open(flag_path).convert('RGBA')
                # 计算目标高度
                target_height = int(self.cell_size * self.FLAG_HEIGHT_RATIO)
                # 按原始比例计算宽度
                original_width, original_height = flag_img.size
                aspect_ratio = original_width / original_height
                target_width = int(target_height * aspect_ratio)
                # 缩放
                self.objects['flag'] = flag_img.resize(
                    (target_width, target_height), 
                    Image.Resampling.LANCZOS
                )
            except Exception as e:
                print(f"   ❌ 错误: 加载旗帜失败 '{flag_path}': {e}")
                all_loaded = False
                self.objects['flag'] = None
        else:
            print(f"   ❌ 错误: 旗帜文件不存在 -> {flag_path}")
            all_loaded = False
            self.objects['flag'] = None
        
        self._objects_ready = all_loaded
        if not self._objects_ready:
            print("   ⚠️  警告: 部分物体图像加载失败。")

    def _load_fonts(self, fonts_paths: dict):
        """加载字体文件"""
        
        flag_font_path = fonts_paths.get('flag_font')
        if flag_font_path and os.path.exists(flag_font_path):
            try:
                # 根据旗帜文字区域高度计算字体大小
                if self.objects.get('flag'):
                    flag_height = self.objects['flag'].height
                    text_area_height = int(flag_height * self.FLAG_TEXT_HEIGHT_RATIO)
                    # 字体大小略小于文字区域高度，留出一些边距
                    font_size = int(text_area_height * 0.8)
                else:
                    font_size = int(self.cell_size * self.FLAG_HEIGHT_RATIO * self.FLAG_TEXT_HEIGHT_RATIO * 0.8)
                
                self.fonts['flag_font'] = ImageFont.truetype(flag_font_path, font_size)
            except Exception as e:
                print(f"   ❌ 错误: 加载字体失败 '{flag_font_path}': {e}")
                self.fonts['flag_font'] = ImageFont.load_default()
        else:
            print(f"   ⚠️  警告: 字体文件不存在 -> {flag_font_path}，使用默认字体")
            self.fonts['flag_font'] = ImageFont.load_default()

    def _draw_text_on_flag(self, text: str) -> Optional[Image.Image]:
        """
        在旗帜上绘制文字
        
        :param text: 要绘制的文字
        :return: 绘制文字后的旗帜图像，如果旗帜未加载则返回 None
        """
        if text in self._flag_texture_cache:
            return self._flag_texture_cache[text]
        
        if self.objects.get('flag') is None:
            return None
        
        # 复制一份旗帜图像
        flag_with_text = self.objects['flag'].copy()
        draw = ImageDraw.Draw(flag_with_text)
        
        flag_width, flag_height = flag_with_text.size
        
        # 计算文字区域
        text_area_x = int(flag_width * self.FLAG_TEXT_AREA_X_RATIO)
        text_area_y = int(flag_height * self.FLAG_TEXT_AREA_Y_RATIO)
        text_area_width = int(flag_width * self.FLAG_TEXT_WIDTH_RATIO)
        text_area_height = int(flag_height * self.FLAG_TEXT_HEIGHT_RATIO)
        
        # 获取字体
        font = self.fonts.get('flag_font', ImageFont.load_default())
        
        # 获取文字边界框以计算居中位置
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # 计算文字在文字区域内的居中位置
        text_x = text_area_x + (text_area_width - text_width) // 2
        text_y = text_area_y + (text_area_height - text_height) // 2
        
        # 绘制白色文字
        draw.text((text_x, text_y), text, fill=(255, 255, 255, 255), font=font)

        if flag_with_text:
            self._flag_texture_cache[text] = flag_with_text
        
        return flag_with_text

    # ==================== 实体生命周期管理 ====================
    
    def login(self, camp: str, position: tuple, mode: str = '3d', instance = Agent) -> str:
        """
        在指定阵营下登录一个新实体
        
        :param camp: 阵营名称
        :param position: 初始位置 (x, y, z)
        :param mode: 移动模式 '2d' 或 '3d'，默认为 '3d'
        :return: 新创建的实体名称（格式："{camp}_{id}"）
        :raises ValueError: 如果登录失败
        """
        # 1. 如果阵营不存在，初始化阵营结构并分配颜色
        if camp not in self.entities:
            self.entities[camp] = {}
            self.teams[camp] = {}
            self._next_id[camp] = 0
            
            # 分配颜色
            if self._available_colors:
                color = self._available_colors.pop(0)
                self._available_colors.append(color) # 循环使用
            else:
                color = (128, 128, 128) # 默认灰色
            self.camp_colors[camp] = color
        
        # 2. 获取下一个可用的 id
        entity_id = self._next_id[camp]
        self._next_id[camp] += 1
        
        # 3. 生成实体名称
        entity_name = f"{camp}_{entity_id}"
        
        # 4. 检查名称是否已存在（理论上不应该发生）
        if entity_name in self.entities[camp]:
            raise ValueError(f"实体名称 '{entity_name}' 已存在（内部错误）")
        
        # 5. 通过控制器创建 Agent 实例
        try:
            agent = self.controller.login_agent(name=entity_name, position=position, mode=mode, camp=camp, instance=instance)
        except Exception as e:
            # 如果登录失败，回退 id 计数器
            self._next_id[camp] -= 1
            raise ValueError(f"创建实体 '{entity_name}' 失败: {e}")
        
        # 6. 存储实体信息
        self.entities[camp][entity_name] = {
            'instance': agent,
            'id': entity_id,
            'team': None  # 默认不属于任何队伍
        }
        
        return entity_name
    
    def logout(self, name: str):
        """
        登出指定实体
        
        :param name: 实体名称（格式："{camp}_{id}"）
        :raises ValueError: 如果实体不存在
        """
        # 1. 解析阵营和实体名称
        camp = self._get_camp_from_name(name)
        if camp is None:
            raise ValueError(f"无法从实体名称 '{name}' 中解析阵营信息")
        
        # 2. 检查实体是否存在
        if camp not in self.entities or name not in self.entities[camp]:
            raise ValueError(f"实体 '{name}' 不存在")
        
        entity_info = self.entities[camp][name]
        agent = entity_info['instance']
        team_name = entity_info['team']
        
        # 3. 如果实体属于某个队伍，从队伍中移除
        if team_name is not None:
            self._remove_from_team(camp, team_name, agent)
        
        # 4. 通过控制器登出 Agent
        try:
            self.controller.logout_agent(name)
        except Exception as e:
            print(f"⚠️  警告: 控制器登出 '{name}' 时出错: {e}")
        
        # 5. 从 entities 中删除
        del self.entities[camp][name]
        
        # 6. 如果阵营为空，清理阵营
        if not self.entities[camp]:
            del self.entities[camp]
            del self.teams[camp]
            del self._next_id[camp]

        # 7. 如果有指令，清除指令
        self.commands[camp] = [t for t in self.commands.get(camp, []) if t[0] != name]
        
    
    # ==================== 队伍管理 ====================
    
    def create_team(self, camp: str, team_name: str, *entity_names):
        """
        创建或重建队伍
        
        如果队伍名已存在，先解散该队伍，再创建同名新队伍。
        将指定的实体加入队伍，并从原队伍中移除。
        
        :param camp: 阵营名称
        :param team_name: 队伍名称
        :param entity_names: 若干实体名称（该阵营下的实体）
        :raises ValueError: 如果阵营不存在、实体不存在或实体不属于该阵营
        """
        # 1. 检查阵营是否存在
        if camp not in self.entities:
            raise ValueError(f"阵营 '{camp}' 不存在")
        
        # 2. 验证所有实体都存在且属于该阵营
        agents_to_add = []
        for entity_name in entity_names:
            if entity_name not in self.entities[camp]:
                print(f"实体 '{entity_name}' 不存在于阵营 '{camp}' 中")
                continue
            entity_info = self.entities[camp][entity_name]
            agents_to_add.append((entity_name, entity_info['instance'], entity_info['team']))
        
        # 3. 如果队伍已存在，先解散
        if team_name in self.teams[camp]:
            self.disband_team(camp, team_name)
        
        # 4. 创建新队伍
        self.teams[camp][team_name] = []
        
        # 5. 将实体加入新队伍
        for entity_name, agent, old_team in agents_to_add:
            # 从原队伍中移除
            if old_team is not None:
                self._remove_from_team(camp, old_team, agent)
            
            # 加入新队伍
            self.teams[camp][team_name].append(agent)
            self.entities[camp][entity_name]['team'] = team_name
    
    def disband_team(self, camp: str, team_name: str):
        """
        解散指定队伍
        
        :param camp: 阵营名称
        :param team_name: 队伍名称
        :raises ValueError: 如果阵营或队伍不存在
        """
        # 1. 检查阵营和队伍是否存在
        if camp not in self.teams:
            raise ValueError(f"阵营 '{camp}' 不存在")
        if team_name not in self.teams[camp]:
            raise ValueError(f"队伍 '{team_name}' 不存在于阵营 '{camp}' 中")
        
        # 2. 获取队伍成员列表
        team_members = self.teams[camp][team_name]
        
        # 3. 将所有成员的 team 字段设为 None
        for agent in team_members:
            agent_name = agent.name
            # 确保实体仍然存在（防止并发问题）
            if agent_name in self.entities[camp]:
                self.entities[camp][agent_name]['team'] = None
        
        # 4. 删除队伍
        del self.teams[camp][team_name]
    
    # ==================== 辅助方法 ====================
    
    def _get_camp_from_name(self, name: str) -> str:
        """
        从实体名称中解析阵营
        
        :param name: 实体名称（格式："{camp}_{id}"）
        :return: 阵营名称，如果格式不正确则返回 None
        """
        # 查找最后一个下划线的位置
        last_underscore = name.rfind('_')
        if last_underscore == -1:
            return None
        
        # 提取阵营名称
        camp = name[:last_underscore]
        
        # 验证后缀是否为数字
        suffix = name[last_underscore + 1:]
        if not suffix.isdigit():
            return None
        
        return camp
    
    def _remove_from_team(self, camp: str, team_name: str, agent):
        """
        从指定队伍中移除一个 agent
        
        :param camp: 阵营名称
        :param team_name: 队伍名称
        :param agent: Agent 实例
        """
        if camp not in self.teams or team_name not in self.teams[camp]:
            return
        
        team = self.teams[camp][team_name]
        
        # 移除 agent
        if agent in team:
            team.remove(agent)
        
        # 如果队伍为空，删除队伍
        if not team:
            del self.teams[camp][team_name]
            print(f"   队伍 '{team_name}' 已清空并删除")
    
    # ==================== 信息查询方法 ====================
    
    def get_entity_info(self, name: str) -> dict:
        """
        获取实体的详细信息
        
        :param name: 实体名称
        :return: 实体信息字典 {'instance': agent, 'id': id, 'team': team_name_or_None, 'camp': camp}
        :raises ValueError: 如果实体不存在
        """
        camp = self._get_camp_from_name(name)
        if camp is None or camp not in self.entities or name not in self.entities[camp]:
            raise ValueError(f"实体 '{name}' 不存在")
        
        info = self.entities[camp][name].copy()
        info['camp'] = camp
        return info
    
    def get_team_members(self, camp: str, team_name: str) -> list[Agent]:
        """
        获取队伍的所有成员
        
        :param camp: 阵营名称
        :param team_name: 队伍名称
        :return: Agent 实例列表
        :raises ValueError: 如果阵营或队伍不存在
        """
        if camp not in self.teams:
            raise ValueError(f"阵营 '{camp}' 不存在")
        if team_name not in self.teams[camp]:
            raise ValueError(f"队伍 '{team_name}' 不存在于阵营 '{camp}' 中")
        
        return self.teams[camp][team_name].copy()
    
    def get_camp_entities(self, camp: str) -> list:
        """
        获取指定阵营的所有实体名称
        
        :param camp: 阵营名称
        :return: 实体名称列表
        :raises ValueError: 如果阵营不存在
        """
        if camp not in self.entities:
            raise ValueError(f"阵营 '{camp}' 不存在")
        
        return list(self.entities[camp].keys())
    
    def get_all_camps(self) -> list:
        """获取所有阵营名称"""
        return list(self.entities.keys())
    
    def get_camp_teams(self, camp: str) -> list:
        """
        获取指定阵营的所有队伍名称
        
        :param camp: 阵营名称
        :return: 队伍名称列表
        :raises ValueError: 如果阵营不存在
        """
        if camp not in self.teams:
            raise ValueError(f"阵营 '{camp}' 不存在")
        
        return list(self.teams[camp].keys())
    
    def print_status(self):
        """打印当前状态"""
        status = ""
        
        if not self.entities:
            status += "无任何阵营或实体）\n"
        else:
            for camp in self.entities:
                entity_count = len(self.entities[camp])
                team_count = len(self.teams.get(camp, {}))
                status += f"\n阵营 '{camp}': {entity_count} 个实体, {team_count} 支队伍\n"
                
                # 打印队伍信息
                if camp in self.teams and self.teams[camp]:
                    status += f"队伍:"
                    for team_name, members in self.teams[camp].items():
                        member_names = [agent.name for agent in members]
                        status += f"\n- {team_name}: {member_names}"
                
                # 打印无队伍的实体
                solo_entities = [
                    name for name, info in self.entities[camp].items()
                    if info['team'] is None
                ]
                if solo_entities:
                    status += f"\n独立实体: {solo_entities}"
        return status

    # ==================== 可视化 ====================

    @property
    def image(self) -> Image.Image:
        """
        获取当前帧的图像，并清理过期的图像缓存。
        
        每次调用此属性时，它会：
        1. 移除所有非当前时间帧的缓存图像。
        2. 检查当前帧的图像是否已在缓存中，如果是则直接返回。
        3. 如果不在，则调用 generate_image() 创建新图像，存入缓存后返回。
        
        :return: PIL.Image.Image 对象
        """
        current_frame = self.controller.current_frame
        
        # 1. 清理过期的图像缓存
        # 创建一个要删除的键的列表，以避免在迭代时修改字典
        expired_frames = [frame for frame in self.image_info if frame != current_frame]
        for frame in expired_frames:
            del self.image_info[frame]
        
        # 2. 检查缓存中是否存在当前帧的图像
        if current_frame in self.image_info:
            return self.image_info[current_frame]
        
        # 3. 如果不存在，则生成新图像
        new_image = self.generate_image()
        
        # 4. 存入缓存并返回
        self.image_info[current_frame] = new_image
        
        return new_image

    def _calculate_wood_orientations(self, terrain_map: np.ndarray) -> np.ndarray:
        """计算所有木板地形的纹理旋转方向。"""
        rows, cols = terrain_map.shape
        visited = np.zeros((rows, cols), dtype=bool)
        rotation_map = np.zeros((rows, cols), dtype=int)
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

        for x in range(rows):
            for y in range(cols):
                if terrain_map[x, y] == self.TERRAIN_WOOD and not visited[x, y]:
                    cluster, queue = [], [(x, y)]
                    visited[x, y] = True
                    
                    while queue:
                        cx, cy = queue.pop(0)
                        cluster.append((cx, cy))
                        for dx, dy in directions:
                            nx, ny = cx + dx, cy + dy
                            if 0 <= nx < rows and 0 <= ny < cols and \
                               terrain_map[nx, ny] == self.TERRAIN_WOOD and not visited[nx, ny]:
                                visited[nx, ny] = True
                                queue.append((nx, ny))
                    
                    xs = [p[0] for p in cluster]
                    ys = [p[1] for p in cluster]
                    height = max(xs) - min(xs) + 1
                    width = max(ys) - min(ys) + 1
                    angle = 90 if height > width else 0
                    
                    for cx, cy in cluster:
                        rotation_map[cx, cy] = angle
                        
        return rotation_map
        
    def _get_terrain_base(self, random_rotation=True) -> Image.Image:
        """获取缓存的静态地面层（包含地面纹理、障碍物和旗帜）"""
        static_ground = self.controller.world.staticground
        obstacles = static_ground.ground
        obstacles_map = np.any(obstacles, axis=-1)
        x_size, y_size, z_size = obstacles.shape
        
        if self._terrain_cache is not None:
            return self._terrain_cache.copy()
        
        # 构建地形图
        terrain_map = np.full((x_size, y_size), self.TERRAIN_LAND, dtype=int)
        markers = static_ground.region_markers
        if 'water' in markers:
            terrain_map[markers['water'][:, :, 0]] = self.TERRAIN_WATER
        if 'sand' in markers:
            terrain_map[markers['sand'][:, :, 0]] = self.TERRAIN_SAND
        if 'wood' in markers:
            terrain_map[markers['wood'][:, :, 0]] = self.TERRAIN_WOOD
        terrain_map[obstacles_map] = self.TERRAIN_OBSTACLE
        
        wood_rotations = self._calculate_wood_orientations(terrain_map)
        
        # 最终图像：宽度对应游戏x轴，高度对应游戏y轴
        # 游戏坐标系：左下角原点，向右x正，向上y正
        # 图像坐标系：左上角原点，向右为正，向下为正
        image = Image.new('RGBA', (x_size * self.cell_size, y_size * self.cell_size))
        
        # 绘制地面纹理
        # 坐标转换（延续原始代码命名风格：img_y控制水平位置，img_x控制垂直位置）：
        #   - img_y = gx * cell_size（游戏x映射到图像水平位置，向右为正）
        #   - img_x = (y_size - 1 - gy) * cell_size（游戏y翻转后映射到图像垂直位置）
        for gx in range(x_size):
            for gy in range(y_size):
                img_y = gx * self.cell_size
                img_x = (y_size - 1 - gy) * self.cell_size
                t_type = terrain_map[gx, gy]
                base_tile = self.textures.get(t_type)
                if base_tile:
                    current_tile = base_tile.copy()
                    if t_type == self.TERRAIN_WOOD:
                        angle = wood_rotations[gx, gy]
                    elif random_rotation:
                        angle = hash((gx, gy)) % 4 * 90
                    else:
                        angle = 0
                    if angle != 0:
                        current_tile = current_tile.rotate(angle)
                    image.paste(current_tile, (img_y, img_x), current_tile)
    
        
        # 更新缓存
        self._terrain_cache = image
        return image.copy()

    def _draw_flags_on_terrain(self, image: Image.Image, markers: dict, x_size: int, y_size: int):
        """
        在地形图上绘制所有旗帜
        
        :param image: 要绘制旗帜的图像
        :param markers: 区域标记字典
        :param x_size: 地图X方向大小
        :param y_size: 地图Y方向大小
        """
        if self.objects.get('flag') is None:
            print("   ⚠️  旗帜图像未加载，跳过旗帜绘制")
            return
        
        # 图像尺寸
        image_width = x_size * self.cell_size
        image_height = y_size * self.cell_size
        
        # 遍历所有以 "flag_" 开头的标记
        flag_keys = [key for key in markers.keys() if key.startswith('flag_')]
        
        for flag_key in flag_keys:
            # 提取旗帜文字（下划线后面的部分）
            flag_text = flag_key[5:]  # 去掉 "flag_" 前缀
            
            # 获取标记数组
            flag_marker = markers[flag_key]
    
            grid_2d = flag_marker[:, :, 0]
            
            # np.where 在 2D 数组上比 3D 更快
            # 返回的是 (row_indices, col_indices)
            # 找到 True 的位置（只在 z=0 平面）
            rows, cols = np.where(grid_2d)
            
            if len(rows) == 0:
                print(f"   ⚠️  旗帜 '{flag_key}' 没有有效位置，跳过")
                continue
            
            # 取第一个 True 的位置（游戏坐标）
            game_x = rows[0]
            game_y = cols[0]
            
            # 绘制带文字的旗帜
            flag_with_text = self._draw_text_on_flag(flag_text)
            if flag_with_text is None:
                continue
            
            flag_width, flag_height = flag_with_text.size
            
            # 坐标转换：游戏坐标 -> 图像坐标
            # 延续原始代码命名风格：img_y控制水平位置，img_x控制垂直位置
            # img_y = game_x * cell_size（向右是游戏x正方向）
            # img_x = (y_size - 1 - game_y) * cell_size（向上是游戏y正方向）
            base_img_y = game_x * self.cell_size
            base_img_x = (y_size - 1 - game_y) * self.cell_size
            
            # 应用偏移（使旗杆根部对齐格子）
            offset_x = self._flag_offset_x
            offset_y = self._flag_offset_y
            
            # paste 参数顺序是 (水平位置, 垂直位置) = (img_y + offset, img_x + offset)
            paste_h = base_img_y + offset_x  # 水平方向偏移
            paste_v = base_img_x + offset_y  # 垂直方向偏移
            
            # 处理边界截断
            src_left = 0
            src_top = 0
            src_right = flag_width
            src_bottom = flag_height
            
            dst_h = paste_h
            dst_v = paste_v
            
            # 左边界截断
            if paste_h < 0:
                src_left = -paste_h
                dst_h = 0
            
            # 上边界截断
            if paste_v < 0:
                src_top = -paste_v
                dst_v = 0
            
            # 右边界截断
            if paste_h + flag_width > image_width:
                src_right = flag_width - (paste_h + flag_width - image_width)
            
            # 下边界截断
            if paste_v + flag_height > image_height:
                src_bottom = flag_height - (paste_v + flag_height - image_height)
            
            # 检查是否有有效的可见区域
            if src_left >= src_right or src_top >= src_bottom:
                print(f"   ⚠️  旗帜 '{flag_key}' 完全超出地图边界，跳过")
                continue
            
            # 裁剪旗帜图像
            cropped_flag = flag_with_text.crop((src_left, src_top, src_right, src_bottom))
            
            # 粘贴旗帜到地形图
            image.paste(cropped_flag, (dst_h, dst_v), cropped_flag)

    
    def generate_image(self, draw_grid=False, draw_border=True, random_rotation=True) -> Image.Image:
        if not self._textures_ready:
            raise RuntimeError("纹理未能成功加载，无法生成图像。")
        

        # 1. 获取缓存的静态地面层 (这是最底层的画布)
        image = self._get_terrain_base(random_rotation)
        draw = ImageDraw.Draw(image)

        # 2. 准备数据
        static_ground = self.controller.world.staticground
        obstacles = static_ground.ground
        x_size, y_size, z_size = obstacles.shape
        fog_mask = static_ground.region_markers.get('fog')
        
        diamond_radius = int(0.8 * self.cell_size) / 2
        circle_radius = int(0.8 * self.cell_size) / (2 * math.sqrt(2))

        # =========================================================================
        # 预计算地形高度图 (Vectorized)
        # =========================================================================
        z_indices = np.arange(z_size)
        # 计算每个 (x, y) 坐标上最高的障碍物索引
        # obstacles (x,y,z) * z_indices (z) -> 广播相乘，非障碍物位置为0，障碍物位置为z索引
        # max(..., axis=-1) -> 得到二维数组 (x,y)，值为该点最高障碍物的z坐标
        obstacle_max_z_map = np.max(obstacles * z_indices, axis=-1)

        # =========================================================================
        # 实体绘制 (Painter's Algorithm)
        # =========================================================================
        # 收集列表: (agent_instance, gx, gy, gz)
        render_list = []
        # 直接遍历字典，O(N) 复杂度，N为实体数，远小于网格数
        for name, agent in self.controller.agents.items():
            # 获取位置，O(1)
            pos = self.controller.world.entity_by_name.get(name)
            if not pos:
                continue
            
            gx, gy, gz = pos
            
            # 越界保护
            if not (0 <= gx < x_size and 0 <= gy < y_size and 0 <= gz < z_size):
                continue

            # 遮挡剔除：只有实体高度 > 该位置地形高度才绘制
            # 注意：这里假设实体必须浮在障碍物上方才能被看到,如果没有障碍物，则障碍物最大索引是0
            if gz > obstacle_max_z_map[gx, gy]-1:

                render_list.append((agent, gx, gy, gz))
        
        # 关键：按 Z 轴高度排序，确保先画低的，再画高的
        render_list.sort(key=lambda item: item[3])

        # 批量绘制实体
        for agent, gx, gy, gz in render_list:
            # 坐标转换：img_y对应gx，img_x对应翻转的gy
            img_y = gx * self.cell_size
            img_x = (y_size - 1 - gy) * self.cell_size
            
            camp = self._get_camp_from_name(agent.name)
            color = self.camp_colors.get(camp, (128, 128, 128))
            border_color = agent.border_color if draw_border else None

            cx = img_y + self.cell_size // 2
            cy = img_x + self.cell_size // 2
            
            if hasattr(agent, 'draw_self') and callable(agent.draw_self):
                radius = diamond_radius if agent.mode == '2d' else circle_radius
                agent.draw_self(draw, cx, cy, radius, color, border_color)
            else:
                if agent.mode == '2d':
                    pts = [(cx, cy - diamond_radius), (cx + diamond_radius, cy), 
                           (cx, cy + diamond_radius), (cx - diamond_radius, cy)]
                    draw.polygon(pts, fill=color, outline=border_color)
                elif agent.mode == '3d':
                    bbox = [cx - circle_radius, cy - circle_radius, cx + circle_radius, cy + circle_radius]
                    draw.ellipse(bbox, fill=color, outline=border_color)

        # =========================================================================
        # 优化点 3: 迷雾绘制 (NumPy Vectorized Masking)
        # =========================================================================
        if fog_mask is not None and self.textures['fog']:
            fog_texture = self.textures['fog']
            
            # 1. 扩展高度图以匹配 fog_mask 的 3D 形状 (x, y, 1)
            # 这样可以将 2D 的障碍物高度与 3D 的 grid 索引进行比较
            obstacle_z_broadcasted = obstacle_max_z_map[:, :, np.newaxis]
            
            # 2. 生成全图 Z 索引网格 (1, 1, z)
            z_grid = np.arange(z_size).reshape(1, 1, z_size)
            
            # 3. 计算“有效迷雾掩码”
            # 条件 A: 该位置有迷雾 (fog_mask 为 True)
            # 条件 B: 该位置高度 > 地面障碍物高度 (z_grid > obstacle_z)
            visible_fog_mask = fog_mask & (z_grid > obstacle_z_broadcasted)
            
            # 4. 获取所有需要绘制迷雾的坐标 (gx, gy, gz)
            # np.where 返回三个数组，分别对应满足条件的 x, y, z 坐标
            fxs, fys, fzs = np.where(visible_fog_mask)
            
            # 5. 如果需要正确处理半透明叠加，必须按 Z 轴排序 (从低到高)
            # np.where 返回的顺序通常是按 x, y, z 顺序的，但不一定保证 z 有序
            # 这里我们显式按 z (fzs) 排序
            if len(fzs) > 0:
                sort_idx = np.argsort(fzs)
                fxs, fys = fxs[sort_idx], fys[sort_idx]
                # fzs = fzs[sort_idx] # 如果后续不需要 z 值，可以不取
            
            # 6. 遍历绘制 (只循环实际存在的迷雾块，跳过空气)
            # zip 相比 for range 稍微慢一点点，但在 Python 3 中通常不是瓶颈
            # 为了极致性能，用下标访问
            num_fog = len(fxs)
            for i in range(num_fog):
                gx = fxs[i]
                gy = fys[i]
                # gz = fzs[i] # 纹理绘制不需要知道 z，只需要按顺序画
                
                img_y = gx * self.cell_size
                img_x = (y_size - 1 - gy) * self.cell_size
                
                # 使用 paste 的 mask 参数处理透明度 (如果是 RGBA 图片，paste 默认就会处理 alpha)
                image.paste(fog_texture, (img_y, img_x), fog_texture)
        
        # 绘制旗帜
        self._draw_flags_on_terrain(image, static_ground.region_markers, x_size, y_size)
        
        # 绘制攻击特效
        for agent in self.controller.agents.values():
            if hasattr(agent, 'draw_attack_effect'):
                agent.draw_attack_effect(image, self.cell_size, y_size)

        # 4. 网格
        if draw_grid:
            grid_color = (128, 128, 128, 128)
            # 垂直线
            for i in range(1, x_size):
                x_pos = i * self.cell_size
                draw.line([(x_pos, 0), (x_pos, image.height)], fill=grid_color)
            # 水平线
            for i in range(1, y_size):
                y_pos = i * self.cell_size
                draw.line([(0, y_pos), (image.width, y_pos)], fill=grid_color)
                    
        return image

    
    # ==================== 任务处理流程 ====================
    
    def receive_tasks(self, camp: str, task_list: list):
        """
        接收上层任务
        
        :param camp: 阵营名称
        :param task_list: 任务列表，格式：[(task_id, task_str), ...]
                         例如：[(1, "攻击敌方基地"), (2, "防守己方基地"), ...]
        :raises ValueError: 如果阵营不存在
        """
        # 1. 检查阵营是否存在
        if camp not in self.entities:
            raise ValueError(f"阵营 '{camp}' 不存在")
        
        # 2. 存储任务列表（覆盖）
        self.tasks[camp] = task_list
    
    def assign_intelligence(self, camp:str, service_name:str, wakeup_data: list):
        """
        分配智能：为任务分配队伍
        
        根据阵营的任务和队伍情况，决定：
        - 哪些队伍执行哪些任务
        - 是否需要调整队伍结构
        
        :param camp: 阵营名称
        
        注：当前为示意性实现
        """
        print(f"🧠 分配智能: 处理阵营 '{camp}'...")
        
        if service_name != "同构集群搜索":
            return
        # 只处理同构集群搜索
        
        # 1. 获取任务列表
        task_list = self.tasks.get(camp, [])
        if not task_list:
            print(f"   ℹ️  阵营 '{camp}' 无任务，跳过")
            self.schedule[camp] = []
            return
        
        # 2. 获取当前队伍列表
        team_names = self.get_camp_teams(camp)
        
        # 3. 示意性实现：简单的任务-队伍分配策略
        # 策略：为每个任务轮流分配一个队伍，如果队伍不够则重复使用
        schedule = []
        
        if not team_names:
            # 如果没有队伍，创建默认队伍
            all_entities = self.get_camp_entities(camp)
            
            if all_entities:
                # 将所有实体组成一个默认队伍
                self.create_team(camp, "default_team", *all_entities)
                team_names = ["default_team"]
            else:
                print(f"   ⚠️  阵营 '{camp}' 无可用实体，无法分配任务")
                self.schedule[camp] = []
                return
        
        # 4. 轮流分配队伍给任务
        # 注意：一个任务可以分配多个队伍，这里简化为每个任务分配一个队伍，并且不考虑一个队伍可以执行几个任务
        for i, (task_id, task_str) in enumerate(task_list):
            # 轮流选择队伍
            team_idx = i % len(team_names)
            team_name = team_names[team_idx]
            schedule.append((task_id, team_name, "额外信息"))
        
        # 5. 存储调度结果
        self.schedule[camp] = schedule
    
    def team_intelligence(self, camp:str, service_name:str, wakeup_data: list):
        """
        队内智能：为队伍成员生成具体指令
        
        根据分配的任务，为每个队伍的每个成员生成可执行的底层指令。
        
        :param camp: 阵营名称
        
        注：当前为示意性实现
        """
        pass

    def register_observer(self, observer):
        """
        注册观察者
        
        :param observer: 观察者对象，需要有 camp 属性和 on_frame_executed 方法
        """
        self._observers[observer.camp] = observer

    def _update_team_intelligence_services(self):
        """
        更新各阵营观察者中的队内智能服务
        
        根据 self.teams 中的队伍信息，动态管理观察者中的服务：
        - 删除已不存在队伍对应的服务
        - 新增缺少服务的队伍对应的服务
        """
        for camp, observer in self._observers.items():
            # 获取该阵营的所有队伍名称
            camp_teams = set(self.teams.get(camp, {}).keys())
            
            # 获取观察者中以 "team_intelligence:" 开头的服务名称
            existing_services = set()
            for service_name in observer._services.keys():
                if service_name.startswith("team_intelligence:"):
                    existing_services.add(service_name)
            
            # 从服务名称中提取队伍名称
            existing_team_names = set()
            for service_name in existing_services:
                team_name = service_name[len("team_intelligence:"):]
                existing_team_names.add(team_name)
            
            # 需要删除的服务（队伍已不存在）
            for team_name in sorted(existing_team_names - camp_teams):
                service_name = f"team_intelligence:{team_name}"
                observer.unregister_service(service_name)
            
            # 需要新增的服务（队伍缺少服务）
            for team_name in sorted(camp_teams - existing_team_names):
                service_name = f"team_intelligence:{team_name}"
                observer.register_service(service_name, self.team_intelligence)
    
    def submit_tasks(self) -> dict:
        """
        递交任务：将所有阵营的指令提交给执行层执行
        
        :return: 控制器执行后的结果字典
        """
        
        # 1. 合并所有阵营的指令
        all_commands = []
        for camp, commands in self.commands.items():
            all_commands.extend(commands)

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