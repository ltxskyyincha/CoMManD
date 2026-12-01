"""
L7_DecisionMaker - 决策制定层

提供最高层的决策功能，包括：
- 接收人类输入
- 理解意图并转换为结构化任务
- 生成任务列表并传递给任务管理层
"""
from Framework.L6_TaskManager.taskmanager import _TaskManager

class _DecisionMaker:
    """
    决策制定层
    
    负责：
    1. 接收人类的自然语言输入
    2. 理解输入的意图和内容
    3. 将意图转换为结构化的任务列表
    4. 传递任务给任务管理层执行
    """
    
    def __init__(self, task_manager: _TaskManager):
        """
        初始化决策制定器
        
        :param task_manager: TaskManager 实例
        """
        self.task_manager = task_manager
        self.camp = task_manager.camp
        
        # 任务ID计数器
        self._next_task_id = 1

        self.human_input = ""
        self.task_sequence = ""

    def register_event(self):
        pass
      
    # ==================== 核心方法 ====================
    
    def say(self, human_input: str):
        """
        运行决策流程：接收人类输入，生成并执行任务
        
        :param human_input: 人类输入的字符串
        """
        
        self.human_input = human_input


    
    def decision_intelligence(self, camp:str, service_name:str, wakeup_data: list) -> list:
        """
        理解人类输入并生成任务列表
        
        这是一个示意性实现，使用简单的关键词匹配和规则系统。
        实际应用中可以使用更复杂的 NLP 技术或 LLM。
        
        :param human_input: 人类输入的字符串
        :return: 任务列表，格式：["总体描述", (id1, "描述1"), ...]
        """
        
        pass
    
    def _get_next_task_id(self) -> int:
        """
        获取下一个任务ID
        
        :return: 任务ID
        """
        task_id = self._next_task_id
        self._next_task_id += 1
        return task_id
    
    # ==================== 便捷方法 ====================
    
    def reset_task_id(self):
        """重置任务ID计数器"""
        self._next_task_id = 1
        print(f"🔄 任务ID计数器已重置")
    
    def get_camp(self) -> str:
        """获取阵营名称"""
        return self.camp
    
    def print_status(self):
        """打印当前状态"""
        print(f"\n{'='*70}")
        print(f"🎮 DecisionMaker 状态")
        print(f"{'='*70}")
        print(f"阵营: '{self.camp}'")
        print(f"下一个任务ID: {self._next_task_id}")
        print(f"{'='*70}\n")
        
        # 同时打印关联的 TaskManager 状态
        self.task_manager.print_status()