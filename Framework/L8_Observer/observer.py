"""
L8_Observer - 观察者层

综合 L5-L7 的所有智能微服务：
- 控制微服务是否执行
- 综合管理日志系统
"""
import threading
from functools import wraps
from Framework.L7_DecisionMaker.decisionmaker import _DecisionMaker


class Event:
    """
    事件类
    
    用于定义可被观察者检测和触发的事件
    """
    
    def __init__(self, *, trigger, callback, mode, data):
        """
        初始化事件
        
        :param trigger: 触发条件函数，无参数，返回 bool
        :param callback: 回调函数，接收 data 作为参数
        :param mode: 事件模式，"once"（触发一次后移除）或 "always"（始终保留）
        :param data: 传递给 callback 的数据
        """
        self.trigger = trigger
        self.callback = callback
        self.mode = mode
        self.data = data


class _Observer:
    """
    观察者层
    
    负责：
    1. 综合管理 L5-L7 的所有智能微服务
    2. 控制各智能节点的执行状态
    3. 综合管理日志系统
    4. 事件检测与触发
    """
    
    def __init__(self, decision_maker: _DecisionMaker, block: bool = True):
        """
        初始化观察者
        
        :param decision_maker: DecisionMaker 实例
        :param block: bool 智能函数执行是否阻塞
        """
        # ==================== 层级引用 ====================
        self.decision_maker = decision_maker
        self.task_manager = decision_maker.task_manager
        self.commander = decision_maker.task_manager.commander
        self.camp = decision_maker.camp
        
        # ==================== 事件系统 ====================
        self._events = []
        
        # ==================== 微服务系统 ====================
        self._services = {}        # {服务名: 服务函数}
        self._service_status = {}  # {服务名: bool}，True 表示执行中
        self._service_wakeup = {}  # {服务名: [参数列表]}
        self._working = {}         # {服务名: [参数列表]}
        
        # 注册自身到 AgentCommander
        self.commander.register_observer(self)
        
        # 注册默认服务
        default_services = {
            "decision_intelligence": self.decision_maker.decision_intelligence,
            "task_management_intelligence": self.task_manager.task_management_intelligence,
            "parallel_judgment_intelligence": self.task_manager.parallel_judgment_intelligence,
            "assign_intelligence": self.commander.assign_intelligence,
        }
        for service_name, service_func in default_services.items():
            self.register_service(service_name, service_func)
        
        self.commander.register_event(self.camp)
        self.task_manager.register_event()
        self.decision_maker.register_event()

        self.block = block
    
    # ==================== 事件系统方法 ====================
    
    def register_event(self, trigger, callback, mode, data):
        """
        注册事件
        
        :param trigger: 触发条件函数，无参数，返回 bool
        :param callback: 回调函数，接收 data 作为参数
        :param mode: 事件模式，"once" 或 "always"
        :param data: 传递给 callback 的数据
        """
        event = Event(trigger=trigger, callback=callback, mode=mode, data=data)
        self._events.append(event)
    
    # ==================== 微服务系统方法 ====================
    
    def _wrap_service(self, service_name: str, service_func):
        """
        包装服务函数，自动处理服务状态
        
        :param service_name: 服务名
        :param service_func: 原始服务函数
        :return: 包装后的服务函数
        """
        @wraps(service_func)
        def wrapper(camp, svc_name, data):
            self._service_status[service_name] = True
            try:
                service_func(camp, svc_name, data)
            finally:
                self._service_status[service_name] = False
        return wrapper
    
    def register_service(self, service_name: str, service_func):
        """
        注册服务
        
        :param service_name: 服务名（字符串）
        :param service_func: 服务函数，接收一个列表参数
        """
        wrapped_func = self._wrap_service(service_name, service_func)
        self._services[service_name] = wrapped_func
        self._service_status[service_name] = False
        self._service_wakeup[service_name] = []
    
    def unregister_service(self, service_name: str):
        """
        删除服务
        
        :param service_name: 服务名
        """
        if service_name in self._services:
            del self._services[service_name]
            del self._service_status[service_name]
            del self._service_wakeup[service_name]
    
    # ==================== 核心回调方法 ====================
    
    def on_frame_executed(self):
        """
        帧执行完成后的通知回调
        
        1. 事件检查：检测并触发满足条件的事件
        2. 处理微服务的状态与执行
        """
        # ==================== 1. 事件检查 ====================
        triggered_events = []
        # 检查所有事件的触发条件
        for event in self._events:
            if event.trigger():
                triggered_events.append(event)
        
        # 处理触发的事件
        for event in triggered_events:
            # 依次执行回调函数
            event.callback(event.data)
            
            # 检查是否需要移除事件
            if event.mode == "once":
                self._events.remove(event)

        # ==================== 2. 处理微服务的状态与执行 ====================
        for service_name, wakeup_data in self._service_wakeup.items():
            # 检查是否需要唤醒且当前未执行
            if wakeup_data and not self._service_status[service_name]:
                # 拷贝唤醒数据
                data_copy = wakeup_data.copy()
                self._working[service_name] = data_copy
                # 清空唤醒列表
                self._service_wakeup[service_name] = []
                # 获取服务函数
                service_func = self._services[service_name]
                
                if self.block:
                    service_func(self.camp, service_name, data_copy)
                else:
                    # 开子线程执行服务，传递阵营、服务名称和数据
                    thread = threading.Thread(
                        target=service_func, 
                        args=(self.camp, service_name, data_copy)
                    )
                    thread.start()