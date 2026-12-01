"""
L6_TaskManager - 任务管理层

提供任务管理与并行判断功能，包括：
- 任务的接收、综合、排序
- 已完成任务的判断和清理
- 可并行任务的识别和调度
"""
from Framework.L5_AgentCommander.agentcommander import _AgentCommander

class _TaskManager:
    """
    任务管理层
    
    负责：
    1. 接收上层的任务指令
    2. 与历史任务进行综合判断
    3. 判断任务完成情况
    4. 对当前任务进行优先级排序
    5. 识别可并行执行的任务
    6. 向实体管理层传递任务
    """
    
    def __init__(self, agent_commander: _AgentCommander, camp: str):
        """
        初始化任务管理器
        
        :param agent_commander: AgentCommander 实例
        :param camp: 阵营名称
        """
        self.commander = agent_commander
        self.camp = camp

        # 任务ID计数器
        self._next_task_id = 1
        
        # 任务序列：["总体描述", ("id1", "具体描述1"), ("id2", "具体描述2"), ...]
        self.task_sequence = []

        self.parallel_tasks = []


    def register_event(self):
        pass
        
    def _get_next_task_id(self) -> int:
        """
        获取下一个任务ID
        
        :return: 任务ID
        """
        task_id = self._next_task_id
        self._next_task_id += 1
        return task_id
    
    # ==================== 核心方法 ====================
    
    def task_management_intelligence(self, camp:str, service_name:str, wakeup_data: list):
        """
        任务管理智能：综合新旧任务，判断完成情况，重新排序
        
        功能：
        1. 判断旧任务中哪些已完成，进行清理
        2. 将新任务与未完成的旧任务进行综合
        3. 根据优先级和逻辑重新排序
        4. 更新 self.task_sequence
        
        :param new_task_sequence: 新任务列表，格式：
                                  ["总体描述", (id1, "具体描述1"), (id2, "具体描述2"), ...]
        
        注：当前为示意性实现
        """
        pass
    
    def parallel_judgment_intelligence(self, camp:str, service_name:str, wakeup_data: list):
        """
        并行判断智能：从任务序列中选出可并行的任务
        
        功能：
        1. 分析任务序列中的任务依赖关系
        2. 识别可以并行执行的任务
        3. 返回可并行任务
        
        注：当前为示意性实现
        """

        self.parallel_tasks = self.get_current_tasks()[1:]
    
    
    # ==================== 信息查询方法 ====================
    
    def get_current_tasks(self) -> list:
        """
        获取当前任务序列
        
        :return: 任务序列（包含总体描述）
        """
        return self.task_sequence.copy()
    
    def print_status(self):
        """打印当前状态"""
        print(f"\n{'='*70}")
        print(f"📊 TaskManager 状态（阵营: '{self.camp}'）")
        print(f"{'='*70}")
        
        if len(self.task_sequence) <= 1:
            print("   （无当前任务）")
        else:
            overall_desc = self.task_sequence[0]
            tasks = self.task_sequence[1:]
            
            print(f"总体描述: \"{overall_desc}\"")
            print(f"具体任务: {len(tasks)} 个")

        print(f"{'='*70}\n")