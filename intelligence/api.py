import os
import requests
import json
import time


# ==================== API 配置 ====================
API_CONFIG = {
    "url": os.environ.get("COMMAND_API_BASE_URL", ""),
    "api_key": os.environ.get("COMMAND_API_KEY", ""),
    "model": "claude-opus-5-outer",
    "thinking": True,
    "debug": False,
    "max_tokens": 32000,       # messages 协议必填字段，仅对 claude 路由生效
}


# ==================== 协议路由 ====================
def _is_claude_model(model_name):
    """模型名（小写）含 claude → 走 /v1/messages（messages 协议）；否则走 cc 协议"""
    return "claude" in (model_name or "").lower() or "gemini" in (model_name or "").lower()


def _build_url(model_name):
    """根据模型名把域名拼成完整接口地址"""
    base = API_CONFIG["url"].rstrip("/")
    # 容错：配置里误填了完整路径 / 带 /v1 后缀时，先剥掉
    for suffix in ("/v1/chat/completions", "/v1/messages", "/v1"):
        if base.endswith(suffix):
            base = base[: -len(suffix)]
            break
    if _is_claude_model(model_name):
        return base + "/v1/messages"
    return base + "/v1/chat/completions"


# ==================== OpenAI → Anthropic 格式转换 ====================
def _openai_tools_to_anthropic(tools):
    """OpenAI function 工具定义 → Anthropic 工具定义"""
    converted = []
    for t in tools or []:
        if t.get("type") != "function":
            continue
        fn = t.get("function", {})
        converted.append({
            "name": fn.get("name", ""),
            "description": fn.get("description", ""),
            "input_schema": fn.get("parameters") or {"type": "object", "properties": {}},
        })
    return converted


def _user_content_to_anthropic(content):
    """用户消息内容（str 或 OpenAI 多模态列表）→ Anthropic content blocks"""
    if content is None:
        return []
    if isinstance(content, str):
        return [{"type": "text", "text": content}] if content else []
    blocks = []
    for part in content:
        ptype = part.get("type")
        if ptype == "text":
            text = part.get("text", "")
            if text:
                blocks.append({"type": "text", "text": text})
        elif ptype == "image_url":
            url = part.get("image_url", {}).get("url", "")
            if url.startswith("data:"):
                # data:image/png;base64,xxxx
                header, _, b64_data = url.partition(",")
                media_type = header[5:].split(";")[0] or "image/png"
                blocks.append({
                    "type": "image",
                    "source": {"type": "base64", "media_type": media_type, "data": b64_data},
                })
            elif url:
                blocks.append({"type": "image", "source": {"type": "url", "url": url}})
    return blocks


def _openai_messages_to_anthropic(message_list):
    """
    OpenAI 格式消息列表 → (system 文本, Anthropic 格式消息列表)

    - system 消息提取到顶层 system 参数
    - assistant 的 tool_calls → tool_use blocks（优先使用 _claude_raw_content 原样回传，
      以保留 thinking 签名等信息）
    - tool 消息 → user 消息中的 tool_result block
    - 连续同角色消息合并（Anthropic 要求 user/assistant 交替）
    """
    system_parts = []
    anthropic_messages = []

    def append_blocks(role, blocks):
        if not blocks:
            return
        if anthropic_messages and anthropic_messages[-1]["role"] == role:
            anthropic_messages[-1]["content"].extend(blocks)
        else:
            anthropic_messages.append({"role": role, "content": list(blocks)})

    for msg in message_list:
        role = msg.get("role")

        if role == "system":
            if msg.get("content"):
                system_parts.append(msg["content"])

        elif role == "user":
            append_blocks("user", _user_content_to_anthropic(msg.get("content")))

        elif role == "assistant":
            raw = msg.get("_claude_raw_content")
            if raw:
                # 原样回传流式收到的 content blocks（过滤空文本块，避免 API 报错）
                blocks = [
                    b for b in raw
                    if not (b.get("type") == "text" and not (b.get("text") or "").strip())
                ]
            else:
                blocks = []
                content = msg.get("content")
                if isinstance(content, str) and content.strip():
                    blocks.append({"type": "text", "text": content})
                for tc in msg.get("tool_calls") or []:
                    args_str = tc.get("function", {}).get("arguments") or ""
                    try:
                        input_obj = json.loads(args_str) if args_str.strip() else {}
                    except json.JSONDecodeError:
                        input_obj = {}
                    if not isinstance(input_obj, dict):
                        input_obj = {}
                    blocks.append({
                        "type": "tool_use",
                        "id": tc.get("id"),
                        "name": tc.get("function", {}).get("name", ""),
                        "input": input_obj,
                    })
            append_blocks("assistant", blocks)

        elif role == "tool":
            block = {
                "type": "tool_result",
                "tool_use_id": msg.get("tool_call_id", ""),
            }
            content = msg.get("content")
            if content:
                block["content"] = content if isinstance(content, str) else str(content)
            append_blocks("user", [block])

    # Anthropic 要求 tool_result 块位于 user 消息内容的最前面
    for m in anthropic_messages:
        if m["role"] == "user":
            tool_results = [b for b in m["content"] if b.get("type") == "tool_result"]
            others = [b for b in m["content"] if b.get("type") != "tool_result"]
            if tool_results and others:
                m["content"] = tool_results + others

    system_text = "\n\n".join(system_parts) if system_parts else None
    return system_text, anthropic_messages


# ==================== 核心函数 ====================
def _api_stream(message_list, tools=None, model = None):
    """内部API调用函数（按模型名自动路由 cc / messages 协议）"""
    if not API_CONFIG["url"] or not API_CONFIG["api_key"]:
        raise ValueError("Set COMMAND_API_BASE_URL and COMMAND_API_KEY before running a model-backed scenario.")
    url = _build_url(model)

    if _is_claude_model(model):
        # ---- Anthropic messages 协议 ----
        system_text, anthropic_messages = _openai_messages_to_anthropic(message_list)
        payload = {
            "model": model,
            "max_tokens": API_CONFIG.get("max_tokens", 8192),
            "messages": anthropic_messages,
            "stream": True,
        }
        if system_text:
            payload["system"] = system_text
        # if API_CONFIG.get("thinking"):
        #     payload["thinking"] = {
        #         "type": "enabled",
        #         "budget_tokens": API_CONFIG.get("thinking_budget", 4096),
        #     }
        if tools:
            payload["tools"] = _openai_tools_to_anthropic(tools)
            payload["tool_choice"] = {"type": "auto"}
        headers = {
            "Content-Type": "application/json",
            # 同时带两种鉴权头，兼容不同中转的要求
            "x-api-key": API_CONFIG["api_key"],
            "Authorization": f"Bearer {API_CONFIG['api_key']}",
            "anthropic-version": "2023-06-01",
        }
    else:
        # ---- OpenAI chat completions（cc）协议 ----
        payload = {
            "model": model,
            "messages": message_list,
            "stream": True,
        }
        # if payload["model"] == "gpt-5.6-luna" and tools:
        #     payload["reasoning_effort"] = "none"
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        headers = {
            "Authorization": f"Bearer {API_CONFIG['api_key']}",
            "Content-Type": "application/json",
        }

    if API_CONFIG.get("debug"):
        print(f"[DEBUG] Request URL: {url}")
        print(f"[DEBUG] Request payload: {json.dumps(payload, ensure_ascii=False, indent=2)}")

    response = requests.post(url, json=payload, headers=headers, stream=True)
    return response


def _process_stream(response, show_reasoning=True, show_content=True, model = None):
    """处理流式响应（按当前模型自动选择协议解析器）"""
    if _is_claude_model(model):
        return _process_stream_claude(response, show_reasoning, show_content)
    return _process_stream_cc(response, show_reasoning, show_content)


def _process_stream_cc(response, show_reasoning=True, show_content=True):
    """处理 OpenAI chat completions（cc）协议的流式响应"""
    if response.status_code != 200:
        error_msg = f"[错误] HTTP {response.status_code}: {response.text}"
        print(error_msg)
        return {'content': '', 'reasoning_content': '', 'tool_calls': None,
                'raw_content_blocks': None, 'error': error_msg}

    full_content = ""
    full_reasoning = ""
    tool_calls = []
    reasoning_started = False
    content_started = False

    for line in response.iter_lines():
        if line:
            line = line.decode('utf-8')

            if line.startswith(':') or not line.startswith('data: '):
                continue

            line = line[6:]

            if line == '[DONE]':
                break

            if not line.strip():
                continue

            try:
                data = json.loads(line)

                if API_CONFIG.get("debug"):
                    print(f"[DEBUG] Chunk: {json.dumps(data, ensure_ascii=False)}")

                if 'choices' in data and len(data['choices']) > 0:
                    choice = data['choices'][0]
                    delta = choice.get('delta', {})

                    # 处理思考内容
                    # ZenMux 返回 "reasoning"，DeepSeek 官方返回 "reasoning_content"
                    reasoning = delta.get('reasoning') or delta.get('reasoning_content')
                    if reasoning:
                        if show_reasoning and not reasoning_started:
                            print("[思考中...]", flush=True)
                            reasoning_started = True
                        full_reasoning += reasoning
                        if show_reasoning:
                            print(reasoning, end='', flush=True)

                    # 处理文本内容
                    content = delta.get('content')
                    if content:
                        if show_content and reasoning_started and not content_started:
                            print("\n[回复...]", flush=True)
                            content_started = True
                        full_content += content
                        if show_content:
                            print(content, end='', flush=True)

                    # 收集工具调用
                    if 'tool_calls' in delta and delta['tool_calls']:
                        for tool_call_delta in delta['tool_calls']:
                            index = tool_call_delta.get('index', 0)

                            while len(tool_calls) <= index:
                                tool_calls.append({
                                    'id': None,
                                    'type': 'function',
                                    'function': {'name': '', 'arguments': ''}
                                })

                            if 'id' in tool_call_delta and tool_call_delta['id']:
                                tool_calls[index]['id'] = tool_call_delta['id']

                            if 'function' in tool_call_delta:
                                func_delta = tool_call_delta['function']
                                if 'name' in func_delta and func_delta['name']:
                                    tool_calls[index]['function']['name'] = func_delta['name']
                                if 'arguments' in func_delta and func_delta['arguments']:
                                    tool_calls[index]['function']['arguments'] += func_delta['arguments']

                    if choice.get('finish_reason'):
                        if reasoning_started or content_started:
                            print()

            except json.JSONDecodeError as e:
                if API_CONFIG.get("debug"):
                    print(f"[DEBUG] JSON decode error: {e}, line: {line}")
                continue

    # 为没有ID的工具调用生成ID
    for i, tc in enumerate(tool_calls):
        if not tc['id']:
            tc['id'] = f"call_{i}_{hash(tc['function']['name']) % 10000}"

    # 过滤掉无效的工具调用
    tool_calls = [tc for tc in tool_calls if tc['function']['name']]

    if API_CONFIG.get("debug"):
        print(f"[DEBUG] Collected reasoning length: {len(full_reasoning)}")
        print(f"[DEBUG] Collected content length: {len(full_content)}")
        print(f"[DEBUG] Collected tool_calls: {tool_calls}")

    return {
        'content': full_content,
        'reasoning_content': full_reasoning,  # 统一用这个名字返回
        'tool_calls': tool_calls if tool_calls else None,
        'raw_content_blocks': None,
        'error': None
    }


def _process_stream_claude(response, show_reasoning=True, show_content=True):
    """处理 Anthropic messages 协议的流式响应（SSE 事件流），返回格式与 cc 协议一致"""
    if response.status_code != 200:
        error_msg = f"[错误] HTTP {response.status_code}: {response.text}"
        print(error_msg)
        return {'content': '', 'reasoning_content': '', 'tool_calls': None,
                'raw_content_blocks': None, 'error': error_msg}

    full_content = ""
    full_reasoning = ""
    tool_calls = []
    raw_blocks = {}      # content block index -> 块内容（用于原样回传，保留 thinking 签名等）
    block_order = []     # 块出现顺序
    tool_index_map = {}  # content block index -> tool_calls 列表下标
    reasoning_started = False
    content_started = False
    newline_printed = False
    error_msg = None

    def emit_thinking(text):
        nonlocal reasoning_started, full_reasoning
        if show_reasoning and not reasoning_started:
            print("[思考中...]", flush=True)
            reasoning_started = True
        full_reasoning += text
        if show_reasoning:
            print(text, end='', flush=True)

    def emit_text(text):
        nonlocal content_started, full_content
        if show_content and reasoning_started and not content_started:
            print("\n[回复...]", flush=True)
            content_started = True
        full_content += text
        if show_content:
            print(text, end='', flush=True)

    for line in response.iter_lines():
        if not line:
            continue
        line = line.decode('utf-8')

        # 只处理 data 行，跳过 event:/注释行
        if line.startswith(':') or not line.startswith('data: '):
            continue

        line = line[6:]

        if line == '[DONE]':  # 官方不发这个，但部分中转会发，兼容一下
            break

        if not line.strip():
            continue

        try:
            data = json.loads(line)
        except json.JSONDecodeError as e:
            if API_CONFIG.get("debug"):
                print(f"[DEBUG] JSON decode error: {e}, line: {line}")
            continue

        if API_CONFIG.get("debug"):
            print(f"[DEBUG] Chunk: {json.dumps(data, ensure_ascii=False)}")

        etype = data.get('type')

        if etype == 'error':
            err = data.get('error', {}) or {}
            error_msg = f"[错误] {err.get('type', 'unknown')}: {err.get('message', '')}"
            print(f"\n{error_msg}")
            break

        elif etype == 'content_block_start':
            idx = data.get('index', 0)
            cb = data.get('content_block', {}) or {}
            btype = cb.get('type')
            block_order.append(idx)

            if btype == 'text':
                raw_blocks[idx] = {"type": "text", "text": ""}
                if cb.get('text'):
                    raw_blocks[idx]['text'] += cb['text']
                    emit_text(cb['text'])
            elif btype == 'thinking':
                raw_blocks[idx] = {"type": "thinking", "thinking": "", "signature": ""}
                if cb.get('thinking'):
                    raw_blocks[idx]['thinking'] += cb['thinking']
                    emit_thinking(cb['thinking'])
            elif btype == 'redacted_thinking':
                raw_blocks[idx] = {"type": "redacted_thinking", "data": cb.get('data', '')}
            elif btype == 'tool_use':
                raw_blocks[idx] = {"type": "tool_use", "id": cb.get('id'),
                                   "name": cb.get('name', ''), "input": {}, "_partial_json": ""}
                tool_index_map[idx] = len(tool_calls)
                tool_calls.append({
                    'id': cb.get('id'),
                    'type': 'function',
                    'function': {'name': cb.get('name', ''), 'arguments': ''}
                })
            else:
                raw_blocks[idx] = dict(cb) if cb else {"type": btype or "unknown"}

        elif etype == 'content_block_delta':
            idx = data.get('index', 0)
            delta = data.get('delta', {}) or {}
            dtype = delta.get('type')

            if dtype == 'text_delta':
                text = delta.get('text', '')
                if text:
                    if raw_blocks.get(idx, {}).get('type') == 'text':
                        raw_blocks[idx]['text'] += text
                    emit_text(text)
            elif dtype == 'thinking_delta':
                t = delta.get('thinking', '')
                if t:
                    if raw_blocks.get(idx, {}).get('type') == 'thinking':
                        raw_blocks[idx]['thinking'] += t
                    emit_thinking(t)
            elif dtype == 'signature_delta':
                sig = delta.get('signature', '')
                if sig and raw_blocks.get(idx, {}).get('type') == 'thinking':
                    raw_blocks[idx]['signature'] += sig
            elif dtype == 'input_json_delta':
                pj = delta.get('partial_json', '')
                if pj:
                    if idx in tool_index_map:
                        tool_calls[tool_index_map[idx]]['function']['arguments'] += pj
                    if raw_blocks.get(idx, {}).get('type') == 'tool_use':
                        raw_blocks[idx]['_partial_json'] += pj

        elif etype == 'message_stop':
            if reasoning_started or content_started:
                print()
                newline_printed = True
            break

        # message_start / message_delta / content_block_stop / ping 无需特殊处理

    if (reasoning_started or content_started) and not newline_printed and not error_msg:
        print()

    # 为没有ID的工具调用生成ID（并同步到原始块，保证与后续 tool_result 对应）
    for idx, pos in tool_index_map.items():
        tc = tool_calls[pos]
        if not tc['id']:
            tc['id'] = f"call_{pos}_{hash(tc['function']['name']) % 10000}"
        if idx in raw_blocks:
            raw_blocks[idx]['id'] = tc['id']

    # 过滤掉无效的工具调用
    tool_calls = [tc for tc in tool_calls if tc['function']['name']]

    # 整理原始 content blocks（解析工具入参 JSON，供后续原样回传）
    ordered_blocks = []
    for idx in block_order:
        b = raw_blocks.get(idx)
        if not b:
            continue
        if b.get('type') == 'tool_use':
            pj = b.pop('_partial_json', '')
            try:
                parsed = json.loads(pj) if pj.strip() else {}
                b['input'] = parsed if isinstance(parsed, dict) else {}
            except json.JSONDecodeError:
                b['input'] = {}
            if not b.get('name'):
                continue
        ordered_blocks.append(b)

    if API_CONFIG.get("debug"):
        print(f"[DEBUG] Collected reasoning length: {len(full_reasoning)}")
        print(f"[DEBUG] Collected content length: {len(full_content)}")
        print(f"[DEBUG] Collected tool_calls: {tool_calls}")

    return {
        'content': full_content,
        'reasoning_content': full_reasoning,  # 统一用这个名字返回
        'tool_calls': tool_calls if tool_calls else None,
        'raw_content_blocks': ordered_blocks if ordered_blocks else None,
        'error': error_msg
    }


def _extract_all_json_objects(s: str) -> list:
    """从字符串中提取所有完整的 JSON 对象"""
    if not s:
        return []

    objects = []
    i = 0

    while i < len(s):
        # 跳过空白字符
        while i < len(s) and s[i] in ' \t\n\r':
            i += 1

        if i >= len(s):
            break

        if s[i] != '{':
            i += 1
            continue

        # 找到 { 开始提取
        start = i
        brace_count = 0
        in_string = False
        escape_next = False

        while i < len(s):
            char = s[i]

            if escape_next:
                escape_next = False
                i += 1
                continue

            if char == '\\' and in_string:
                escape_next = True
                i += 1
                continue

            if char == '"' and not escape_next:
                in_string = not in_string
                i += 1
                continue

            if in_string:
                i += 1
                continue

            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    objects.append(s[start:i + 1])
                    i += 1
                    break

            i += 1

    return objects


def _execute_tool_call(tool_call, tool_functions):
    """执行单个工具调用（兼容多 JSON 对象连接的情况）"""
    function_name = tool_call['function']['name']
    args_str = tool_call['function']['arguments']

    if API_CONFIG.get("debug"):
        print(f"[DEBUG] Tool call: {function_name}")
        print(f"[DEBUG] Raw arguments: {repr(args_str)}")

    # 处理空参数情况
    if not args_str or args_str.strip() == '':
        function_args = {}
        if tool_functions and function_name in tool_functions:
            try:
                result = tool_functions[function_name](**function_args)
                return function_name, function_args, result
            except Exception as e:
                return function_name, function_args, f"执行错误: {e}"
        else:
            return function_name, function_args, f"错误：未找到函数 {function_name}"

    # 尝试提取所有 JSON 对象
    json_objects = _extract_all_json_objects(args_str)

    if not json_objects:
        return function_name, {}, f"参数解析错误: 无法提取有效的 JSON 对象"

    # 单个 JSON 对象：正常处理
    if len(json_objects) == 1:
        try:
            function_args = json.loads(json_objects[0])
        except json.JSONDecodeError as e:
            print(f"[参数解析错误] 函数: {function_name}")
            print(f"[参数解析错误] 原始参数: {repr(args_str)}")
            return function_name, {}, f"参数解析错误: {e}"

        if tool_functions and function_name in tool_functions:
            try:
                result = tool_functions[function_name](**function_args)
                return function_name, function_args, result
            except Exception as e:
                return function_name, function_args, f"执行错误: {e}"
        else:
            return function_name, function_args, f"错误：未找到函数 {function_name}"

    # 多个 JSON 对象：分别执行并合并结果
    if API_CONFIG.get("debug"):
        print(f"[DEBUG] 检测到多个 JSON 对象 ({len(json_objects)}个)，将分别执行")

    all_args = []
    merged_results = {}

    for obj_str in json_objects:
        try:
            args = json.loads(obj_str)
            all_args.append(args)
        except json.JSONDecodeError as e:
            print(f"[参数解析错误] 跳过无效 JSON: {repr(obj_str)}")
            continue

        if tool_functions and function_name in tool_functions:
            try:
                result = tool_functions[function_name](**args)
                # 使用第一个参数值作为 key（通常是查询的标识）
                first_value = list(args.values())[0] if args else len(merged_results)
                key = str(first_value)  # 确保可哈希
                merged_results[key] = result
            except Exception as e:
                key = list(args.values())[0] if args else str(len(merged_results))
                merged_results[key] = f"执行错误: {e}"

    return function_name, {"_multi_call": True, "calls": all_args}, merged_results


def _fix_tool_calls_arguments(tool_calls):
    """
    修正 tool_calls 中的 arguments 字段
    处理：1. 空字符串 → "{}"  2. 多个 JSON 对象连接 → 只保留第一个
    """
    if not tool_calls:
        return tool_calls

    fixed_calls = []
    for tc in tool_calls:
        args_str = tc['function']['arguments']

        # 处理空字符串的情况 → 修正为有效的空 JSON 对象
        if not args_str or args_str.strip() == '':
            fixed_call = {
                'id': tc['id'],
                'type': tc['type'],
                'function': {
                    'name': tc['function']['name'],
                    'arguments': '{}'  # 修正为有效的空 JSON 对象
                }
            }
            fixed_calls.append(fixed_call)
            continue

        # 提取所有 JSON 对象（处理 Gemini 的多 JSON 连接问题）
        json_objects = _extract_all_json_objects(args_str)

        if not json_objects:
            # 无法提取有效 JSON，使用空对象
            fixed_call = {
                'id': tc['id'],
                'type': tc['type'],
                'function': {
                    'name': tc['function']['name'],
                    'arguments': '{}'
                }
            }
            fixed_calls.append(fixed_call)
        elif len(json_objects) == 1:
            # 单个 JSON 对象，保持原样
            fixed_calls.append(tc)
        else:
            # 多个 JSON 对象，只保留第一个
            fixed_call = {
                'id': tc['id'],
                'type': tc['type'],
                'function': {
                    'name': tc['function']['name'],
                    'arguments': json_objects[0]
                }
            }
            fixed_calls.append(fixed_call)

    return fixed_calls


def _build_tool_result_messages(tool_calls, tool_functions, show_tool_calls=True):
    """执行工具调用并构建结果消息（支持图像返回）"""
    tool_messages = []

    for tool_call in tool_calls:
        func_name, func_args, func_result = _execute_tool_call(tool_call, tool_functions)

        if show_tool_calls:
            args_str = ", ".join([f"{k}={repr(v)}" for k, v in func_args.items()])
            # 对于图像结果，显示简化输出
            if isinstance(func_result, dict) and func_result.get('__image__'):
                print(f"[工具: {func_name}({args_str}) → [图像数据已获取]]")
            else:
                print(f"[工具: {func_name}({args_str}) → {func_result}]")

        # 检查结果是否包含图像数据
        if isinstance(func_result, dict) and func_result.get('__image__'):
            base64_data = func_result.get('base64', '')
            img_format = func_result.get('format', 'png')
            message_text = func_result.get('message', '图像已获取')
            detail = func_result.get('detail', 'auto')  # 可配置图像清晰度

            # 添加文本形式的工具结果（保持兼容性）
            tool_messages.append({
                "role": "tool",
                "tool_call_id": tool_call['id'],
                "content": message_text
            })

            # 添加图像作为单独的用户消息，让模型能够看到图像
            # （claude 路由时会自动转换为 Anthropic image block 并与 tool_result 合并）
            data_url = f"data:image/{img_format};base64,{base64_data}"
            # print(data_url)
            image_message = {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"[系统：以下是工具 {func_name} 返回的图像，请基于此图像继续分析]"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": data_url,
                            "detail": detail
                        }
                    }
                ]
            }
            tool_messages.append(image_message)
        else:
            tool_messages.append({
                "role": "tool",
                "tool_call_id": tool_call['id'],
                "content": str(func_result)
            })

    if show_tool_calls and tool_messages:
        print()

    return tool_messages


# ==================== 图像工具辅助函数 ====================
def create_image_result(pil_image, message="图像已获取", format="PNG", detail="auto"):
    """
    创建图像工具返回结果的辅助函数

    Args:
        pil_image: PIL Image 对象
        message: 描述文本
        format: 图像格式 (PNG, JPEG, etc.)
        detail: 图像理解精度 (low/high/auto)

    Returns:
        dict: 包含 __image__ 标记的结果字典
    """
    import base64
    from io import BytesIO

    if pil_image is None:
        return {"__image__": False, "message": "图像不可用"}

    try:
        buffered = BytesIO()
        # 如果是 RGBA 模式且要保存为 JPEG，需要转换
        if format.upper() == "JPEG" and pil_image.mode == "RGBA":
            pil_image = pil_image.convert("RGB")
        pil_image.save(buffered, format=format.upper())
        img_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')

        return {
            "__image__": True,
            "base64": img_base64,
            "format": format.lower(),
            "message": message,
            "detail": detail
        }
    except Exception as e:
        return {"__image__": False, "message": f"图像转换失败: {e}"}

from intelligence.chat_logging import auto_log

# ==================== 主要API ====================
def chat_stream(
    user_message,
    system_message="你是一个helpful的AI助手。",
    tools=None,
    tool_functions=None,
    max_iterations=10,
    show_tool_calls=True,
    show_reasoning=True,
    model=None,
    thinking=None,
    debug=None
):
    """
    流式对话函数，自动处理工具调用（支持思考模式）

    模型名（小写）含 "claude" 时自动走 /v1/messages（Anthropic messages 协议），
    其他模型走 /v1/chat/completions（cc 协议）。对外的消息格式统一为 OpenAI 格式。

    Args:
        user_message (str): 用户消息
        system_message (str): 系统消息
        tools (list): 工具定义列表（OpenAI格式，claude 路由时自动转换）
        tool_functions (dict): 工具函数映射表
        max_iterations (int): 最大迭代次数
        show_tool_calls (bool): 是否显示工具调用信息
        show_reasoning (bool): 是否显示思考过程
        model (str): 指定模型名称
        thinking (bool): 是否启用思考模式
        debug (bool): 是否启用调试模式

    Returns:
        dict: 包含完整对话历史和最终结果
    """
    # 临时修改配置

    start_time = time.time()

    print("完整提示词：")
    print(user_message)
    # 初始化消息列表
    message_list = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_message}
    ]

    iteration = 0
    final_content = ""
    all_tool_calls = []

    while iteration < max_iterations:
        iteration += 1

        if API_CONFIG.get("debug"):
            print(f"\n[DEBUG] === Iteration {iteration} ===")
            print(f"[DEBUG] Messages: {json.dumps(message_list, ensure_ascii=False, indent=2)}")

        while True:
            try:
                response = _api_stream(message_list, tools=tools, model = model)
                print(response)
                result = _process_stream(
                    response,
                    show_reasoning=show_reasoning,
                    show_content=True,
                    model=model
                )
                break
            except Exception as e:
                print(f"[请求异常，1秒后重试] {type(e).__name__}: {e}")
                time.sleep(1)

        if result.get('error'):
            return {
                'success': False,
                'error': result['error'],
                'messages': message_list,
                'iterations': iteration
            }

        final_content = result['content']

        # 如果没有工具调用，对话结束
        if not result['tool_calls']:
            break

        all_tool_calls.extend(result['tool_calls'])

        # 修正 tool_calls 中的 arguments（处理 Gemini 等模型的多 JSON 对象连接问题）
        fixed_tool_calls = _fix_tool_calls_arguments(result['tool_calls'])

        # 有工具调用，添加助手消息
        assistant_message = {
            "role": "assistant",
            "content": result['content'] if result['content'] else "",
            "reasoning_content": result['reasoning_content'],
            "tool_calls": fixed_tool_calls  # 使用修正后的 tool_calls
        }

        # claude 路由：保存原始 content blocks，回传时可原样携带（thinking 签名等）
        if result.get('raw_content_blocks'):
            assistant_message["_claude_raw_content"] = result['raw_content_blocks']

        message_list.append(assistant_message)

        # 执行工具调用并获取结果消息（包括可能的图像消息）
        tool_messages = _build_tool_result_messages(
            result['tool_calls'],
            tool_functions,
            show_tool_calls
        )

        message_list.extend(tool_messages)

    end_time = time.time()
    print(f"\n耗时{int(end_time-start_time)}s")

    return {
        'success': True,
        'content': final_content,
        'messages': message_list,
        'iterations': iteration,
        'tool_calls': all_tool_calls if all_tool_calls else None
    }


# chat_stream = auto_log(chat_stream)

def chat_simple(user_message, system_message="你是一个helpful的AI助手。", model=None, thinking=None):
    """简单对话函数"""
    result = chat_stream(
        user_message=user_message,
        system_message=system_message,
        tools=None,
        tool_functions=None,
        show_tool_calls=False,
        show_reasoning=True,
        model=model,
        thinking=thinking
    )

    if result['success']:
        return result['content']
    else:
        return f"[错误] {result.get('error', '未知错误')}"


def set_model(model_name):
    """设置默认模型"""
    API_CONFIG["model"] = model_name


def set_thinking(enabled=True):
    """设置是否启用思考模式（claude 路由时生效，发送 thinking 参数）"""
    API_CONFIG["thinking"] = enabled


def set_debug(enabled=True):
    """设置是否启用调试模式"""
    API_CONFIG["debug"] = enabled


def set_api_key(api_key):
    """设置API密钥"""
    API_CONFIG["api_key"] = api_key


def set_base_url(url):
    """设置API基础URL（只填域名即可，路径自动路由）"""
    API_CONFIG["url"] = url


def set_max_tokens(n):
    """设置 messages 协议的 max_tokens（仅 claude 路由使用）"""
    API_CONFIG["max_tokens"] = n


def get_config():
    """获取当前配置"""
    return API_CONFIG.copy()


# ==================== 使用示例 ====================
if __name__ == "__main__":
    print("=" * 50)
    print("示例：带工具调用的对话")
    print("=" * 50)

    # set_model("claude-sonnet-4-5")  # 模型名含 claude → 自动走 /v1/messages

    # 定义工具
    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "获取指定城市的天气信息",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "城市名称"
                        }
                    },
                    "required": ["city"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "calculate",
                "description": "执行数学计算",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "数学表达式"
                        }
                    },
                    "required": ["expression"]
                }
            }
        }
    ]

    def get_weather(city):
        weather_data = {
            "北京": "晴天，气温25°C",
            "上海": "多云，气温28°C"
        }
        return weather_data.get(city, f"{city}天气数据暂不可用")

    def calculate(expression):
        try:
            result = eval(expression)
            return f"{expression} = {result}"
        except Exception as e:
            return f"计算错误: {e}"

    tool_functions = {
        "get_weather": get_weather,
        "calculate": calculate
    }

    result = chat_stream(
        user_message="北京今天天气怎么样？顺便帮我算一下 123*456",
        tools=tools,
        tool_functions=tool_functions,
        show_tool_calls=True,
        show_reasoning=True
    )

    print(f"\n迭代次数: {result['iterations']}")
    print(f"成功: {result['success']}")