## 手写ReAct循环

### 需求如下

命令行形式。例如：`python -m bare_agent "<提示词>"`。运行1次任务即退出。

只允许用`anthropic, openai`（二选一）、`httpx`，其余用标准库。

循环主干在150行，整个项目在200行。

不用框架，不做会话持久化。

可用工具，定义在`tools.py`。
- `get_weather(city)`。输入城市名，调用Open-Meteo返回温度等结构化字典，失败返回明确错误。
- `web_fetch(url)`。输入URL，调用`httpx`获取，用`html.parser`去除标签，取标题+正文2000个字符。超时10s。
- `calc(expr)`。输入算术表达式，用`ast`解析白名单节点（数字、`+-*/()`），禁止`eval`。
- `read_local_file(path)`。输入`./data/`下相对路径，读取文本文件，取前2000字符。禁止`../`穿越。
- `query_sql(sql)`。预置`data/demo.db`，只允许只读`select`（`sqlite3`标准库）。

核心lool需求。

```python
messages = [system_prompt, {"role": "user", "content": task}]
for step in range(MAX_STEPS):              # MAX_STEPS = 8
    resp = call_llm(messages, tools)       # 只做一次朴素调用，无重试
    if no_tool_call(resp):
        print(resp.text); return
    for call in resp.tool_calls:           # 支持一次返回多个工具调用
        result = dispatch(call.name, call.args)        # 未知工具名 → 返回错误字符串
        messages.append(tool_result(call.id, result))  # 按 tool_use_id 回填
```

每轮打印`[step N] tool=xxx args=...`和耗时，便于观察循环。必须处理以下四种情况：
- 工具名不存在。
- 工具抛出异常。
- 1次返回多个工具调用。
- 达到`MAX_STEPS`时优雅退出并说明未完成。

系统提示词。明确可用工具、何时调用、失败时如何改参数重试，信息足够时直接给最终答复。

工具描述。`description`和参数明确边界。

### 验收用例

单个工具。“北京今天天气怎么样”，恰好调用`get_weather`1次。

多步串联。"查北京天气，再算25度和他们相差多少度"。至少调用`get_weather, calc`。

异常不崩溃。故意触发非法表达式、失败URL、不存在的工具，错误作为`tool_result`回填。LLM绕开或给出说明，程序不崩溃。
