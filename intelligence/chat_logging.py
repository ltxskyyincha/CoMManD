# -*- coding: utf-8 -*-
"""
chat_stream 日志工具
====================

原理：chat_stream 内部所有输出都走 print，而 print 在调用时才查找 sys.stdout，
所以用 contextlib.redirect_stdout 把 stdout 临时换成一个 "Tee" 流
（同时写终端和文件），就能在完全不改 chat_stream 内部代码的前提下，
把整个执行过程（提示词、思考、回复、工具调用、耗时……）记录下来。

两种接入方式（二选一）：

方式一（推荐）：各个类继承 ChatLogMixin，调用处加个 self.
----------------------------------------------------------
    from chat_logging import ChatLogMixin

    class ReportAgent(ChatLogMixin):
        log_enabled = True                      # 必须显式开启（默认 False）
        log_fields = ("name", "model")          # 参与文件名的成员变量
        def __init__(self):
            self.name = "report"
            self.model = "claude-opus-5-outer"
        def run(self, text):
            return self.chat_stream(user_message=text, model=self.model)

    # 日志 → logs/ReportAgent_report_claude-opus-5-outer.txt

方式二（类文件零改动）：在定义 chat_stream 的模块末尾加两行
----------------------------------------------------------
    from chat_logging import auto_log
    chat_stream = auto_log(chat_stream)

    auto_log 会沿调用栈自动找到调用方法所属的实例（帧局部变量里的 self），
    仅当该实例的 log_enabled 为 True 时才记日志（文件名 = 类名 + log_fields）。
    开启方式：类里写 log_enabled = True，或在 main 里 agent.log_enabled = True。
    实例未开启、或栈上找不到实例时，都退化为直接执行、不记日志。
"""

import functools
import inspect
import re
import sys
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

DEFAULT_LOG_FIELDS = ("name", "model")   # 实例上不存在的字段会被自动跳过
DEFAULT_LOG_DIR = "logs"


class _Tee:
    """把写入的内容同时转发给多个流（终端 + 日志文件）。"""

    def __init__(self, *streams):
        self._streams = streams

    def write(self, data):
        for s in self._streams:
            s.write(data)
        return len(data)

    def flush(self):
        # chat_stream 里大量 print(..., flush=True)，这里会把文件也同步刷盘，
        # 因此可以在跑长任务时直接 tail -f 日志文件
        for s in self._streams:
            s.flush()

    def isatty(self):
        return False


def _sanitize(value):
    """把成员变量的值转成文件名安全的片段（保留中文，替换非法字符）。"""
    return re.sub(r'[\\/:*?"<>|\s]+', "-", str(value)).strip("-") or "unknown"


def _log_path(instance, data = {}):
    """类名 + log_fields 指定的成员变量 → 日志文件路径。"""
    fields = getattr(instance, "log_fields", DEFAULT_LOG_FIELDS)
    log_dir = Path(getattr(instance, "log_dir", DEFAULT_LOG_DIR))

    parts = [instance.__class__.__name__]
    if not data:
        for name in fields:
            value = getattr(instance, name, None)
            if value is not None:
                parts.append(_sanitize(value))
    else:
        for value in data.values():
            parts.append(_sanitize(value))

    log_dir.mkdir(parents=True, exist_ok=True)
    # 如果想"每次调用单独一个文件"，把时间戳拼进文件名即可，例如：
    return log_dir / ("_".join(parts) + f"_{datetime.now():%Y%m%d_%H%M%S}.txt")
    return log_dir / ("_".join(parts) + ".txt")


def _run_logged(instance, func, args, kwargs):
    """核心：把 stdout 复制一份到日志文件，然后执行 func。"""
    path = _log_path(instance)
    console = sys.stdout                      # 进入重定向前的真实终端
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"\n{'=' * 24} {datetime.now():%Y-%m-%d %H:%M:%S} {'=' * 24}\n")
        with redirect_stdout(_Tee(console, f)):
            return func(*args, **kwargs)


# ---------------------------------------------------------------------------
# 方式一：Mixin
# ---------------------------------------------------------------------------

class ChatLogMixin:
    """继承后获得带日志的 self.chat_stream()，参数与原函数完全一致。

    可在子类覆盖：
        log_enabled —— 是否记日志，默认 False，必须显式设为 True 才开启
        log_fields  —— 参与文件名的成员变量名元组，默认 ("name", "model")
        log_dir     —— 日志目录，默认 "logs"
    """

    log_enabled = False
    log_fields = DEFAULT_LOG_FIELDS
    log_dir = DEFAULT_LOG_DIR

    def chat_stream(self, *args, **kwargs):
        # ↓↓ 改成你定义 chat_stream 的实际模块名（放在方法内延迟导入，避免循环依赖）
        from intelligence.api import chat_stream as _raw_chat_stream
        if not self.log_enabled:              # 未显式开启 → 直接执行，不产生任何日志
            return _raw_chat_stream(*args, **kwargs)
        return _run_logged(self, _raw_chat_stream, args, kwargs)


# ---------------------------------------------------------------------------
# 方式二：自动定位调用者实例
# ---------------------------------------------------------------------------

def _find_caller_instance():
    """沿调用栈向上，找到第一个局部变量里有 self 的帧，返回该实例。"""
    frame = inspect.currentframe()
    try:
        frame = frame.f_back.f_back           # 跳过本函数和 wrapper 自身
        while frame is not None:
            instance = frame.f_locals.get("self")
            if instance is not None:
                return instance
            frame = frame.f_back
        return None
    finally:
        del frame                             # 避免帧引用循环导致对象延迟释放


def auto_log(func):
    """包装 chat_stream：仅当调用者实例显式设置 log_enabled = True 时记日志。"""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        instance = _find_caller_instance()
        if instance is None or not getattr(instance, "log_enabled", False):
            return func(*args, **kwargs)      # 未开启（或找不到实例）→ 原样执行
        return _run_logged(instance, func, args, kwargs)

    return wrapper
