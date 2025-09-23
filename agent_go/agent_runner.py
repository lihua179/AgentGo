# -*- coding: utf-8 -*-
"""
@author: Cline
@file: agent_runner.py
@time: 2025/7/30 12:35
@describe: 智能体运行器 v1.2，适配 UAP v1.1 协议并增加动态 Prompt
"""
import re
import json
import time
import inspect
import os
import pkgutil
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

# --- 从本地模块导入 ---
try:
    from .tool import logger
    from .chat_api import ChatAPI
    from .tools import vision
except ImportError:
    from tool import logger
    from chat_api import ChatAPI
    from tools import vision


class ToolRegistry:
    """工具注册与调用中心"""

    def __init__(self):
        self._tools = {}
        logger.info("ToolRegistry initialized.")

    def register(self, tool_set: object, namespace: str):
        """注册一个工具集（一个模块或类实例）。"""
        self._tools[namespace] = tool_set
        logger.info(f"Tool set '{namespace}' registered.")

    def generate_tool_descriptions(self) -> str:
        """动态生成所有已注册工具的描述字符串，用于注入到Prompt中。"""
        descriptions = []
        for namespace, tool_set in self._tools.items():
            descriptions.append(f"### 工具集: `{namespace}`")

            set_doc = inspect.getdoc(tool_set)
            if set_doc:
                descriptions.append(f"  **描述**: {set_doc.strip()}")

            # 特殊处理MCP工具 - 动态获取具体工具描述
            if namespace == "mcp_tools":
                descriptions.extend(self._generate_mcp_tool_descriptions())
            else:
                for name, func in inspect.getmembers(tool_set, inspect.isfunction):
                    if name.startswith('_'):
                        continue

                    doc = inspect.getdoc(func)
                    descriptions.append(f"\n  **工具: `{namespace}.{name}({doc})`**")

            descriptions.append("-" * 20)

        return "\n".join(descriptions)

    def _generate_mcp_tool_descriptions(self) -> List[str]:
        """生成MCP工具的具体描述"""
        mcp_descriptions = []

        try:
            # 使用简化的MCP同步调用获取工具列表
            from .tools.mcp_simple_sync import initialize_mcp_tools_simple, list_mcp_tools_simple

            # 确保MCP工具已初始化
            initialize_mcp_tools_simple()

            # 获取所有MCP工具
            all_tools = list_mcp_tools_simple()

            for server_name, tools in all_tools.items():
                mcp_descriptions.append(f"\n  **MCP服务器: {server_name}**")

                # 添加服务器级别的工具调用说明
                mcp_descriptions.append(f"\n    **工具: `mcp_tools.call_mcp_tool(server_name='{server_name}', tool_name='工具名', **参数)`**")
                mcp_descriptions.append(f"    - **功能**: 调用{server_name}服务器的具体工具")

                # 添加可用的具体工具列表
                mcp_descriptions.append(f"    - **可用工具**: {', '.join(tools)}")

                # 添加常用工具的详细说明和智能交互指南
                if server_name == "browser-mcp":
                    browser_tools_desc = {
                        "browser-start": "启动浏览器实例",
                        "browser-stop": "停止浏览器并释放资源",
                        "browser-navigate": "导航到指定URL",
                        "browser-click": "点击页面元素",
                        "browser-type-text": "在输入框中输入文本",
                        "browser-get-element": "获取页面元素信息",
                        "browser-get-interactive-elements": "获取页面所有可交互元素",
                        "browser-find-elements-by-text": "根据文本内容查找元素",
                        "browser-find-elements-by-keywords": "根据关键词查找元素",
                        "browser-screenshot": "对当前页面截图",
                        "browser-get-page-source": "获取页面HTML源码"
                    }

                    mcp_descriptions.append(f"    - **常用工具说明**:")
                    for tool, desc in browser_tools_desc.items():
                        if tool in tools:
                            mcp_descriptions.append(f"      - `{tool}`: {desc}")

                    # 添加智能浏览器交互范式指南
                    mcp_descriptions.append(f"\n    - **智能浏览器交互范式**:")
                    mcp_descriptions.append(f"      - **核心原则**: 先分析页面结构，再选择最佳XPath策略")
                    mcp_descriptions.append(f"      - **推荐流程**:")
                    mcp_descriptions.append(f"        1. 使用 `browser-get-interactive-elements` 获取所有可交互元素")
                    mcp_descriptions.append(f"        2. 使用 `browser-get-page-source` 分析页面结构")
                    mcp_descriptions.append(f"        3. 基于元素特征生成候选XPath（优先ID > name > class > 组合属性）")
                    mcp_descriptions.append(f"        4. 使用 `browser-get-element` 验证元素存在性")
                    mcp_descriptions.append(f"        5. 执行交互操作（搜索框建议：XPath点击+JavaScript输入）")
                    mcp_descriptions.append(f"      - **通用XPath模式**:")
                    mcp_descriptions.append(f"        - 搜索框: `//input[@type='search']`, `//input[@type='text']`, `//input[contains(@name, 'q')]`")
                    mcp_descriptions.append(f"        - 按钮: `//button[@type='submit']`, `//input[@type='submit']`, `//button[contains(text(), '搜索')]`")
                    mcp_descriptions.append(f"        - 链接: `//a[contains(text(), '文本')]`, `//a[@href='url']`")
                    mcp_descriptions.append(f"      - **智能搜索策略**:")
                    mcp_descriptions.append(f"        1. XPath点击激活: `call_mcp_tool('browser-mcp', 'browser-click', xpath='//input[@type=\\'search\\']')`")
                    mcp_descriptions.append(f"        2. JavaScript输入: `call_mcp_tool('browser-mcp', 'browser-execute-javascript', script=\"document.querySelector('input[type=\\\\\\'search\\\\\\']').value=\\\\\\'搜索文本\\\\\\';\")`")
                    mcp_descriptions.append(f"        3. 点击搜索: `call_mcp_tool('browser-mcp', 'browser-click', xpath='//button[@type=\\'submit\\']')`")

        except Exception as e:
            logger.error(f"生成MCP工具描述失败: {e}")
            mcp_descriptions.append("\n    **注意**: MCP工具描述生成失败，只能使用通用接口")

        return mcp_descriptions

    def call(self, tool_name: str, args_json: str) -> Any:
        """根据工具名称和JSON格式的参数，查找并执行工具。"""
        logger.info(f"Executing tool '{tool_name}' with args: {args_json}")

        if '.' not in tool_name:
            raise ValueError(f"Invalid tool name format. Expected 'namespace.function', got '{tool_name}'.")
        namespace, func_name = tool_name.split('.', 1)

        if namespace not in self._tools:
            raise NameError(f"Tool set '{namespace}' not found.")

        tool_set = self._tools[namespace]
        func = getattr(tool_set, func_name, None)

        if not func or not callable(func):
            raise NameError(f"Function '{func_name}' not found or not callable in tool set '{namespace}'.")

        try:
            args = json.loads(args_json) if args_json else {}
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in arguments for tool '{tool_name}': {e}") from e

        try:
            # 特殊处理MCP工具
            if namespace == "mcp_tools":
                # 使用简化的MCP同步调用
                from .tools.mcp_simple_sync import (
                    call_mcp_tool_simple,
                    list_mcp_servers_simple,
                    list_mcp_tools_simple,
                    initialize_mcp_tools_simple
                )

                # 根据函数名调用相应的MCP方法
                if func_name == "call_mcp_tool":
                    server_name = args.get("server_name")
                    tool_name = args.get("tool_name")
                    tool_args = {k: v for k, v in args.items()
                               if k not in ["server_name", "tool_name"]}

                    if server_name and tool_name:
                        logger.info(f"通过简化同步调用MCP工具: {server_name}.{tool_name}")
                        result = call_mcp_tool_simple(server_name, tool_name, **tool_args)
                        return result
                    else:
                        return json.dumps({
                            "success": False,
                            "error": "缺少必需的server_name或tool_name参数"
                        }, ensure_ascii=False)

                elif func_name == "list_mcp_servers":
                    servers = list_mcp_servers_simple()
                    return json.dumps({
                        "success": True,
                        "servers": servers
                    }, ensure_ascii=False)

                elif func_name == "list_mcp_tools":
                    server_name = args.get("server_name")
                    tools = list_mcp_tools_simple(server_name)
                    return json.dumps({
                        "success": True,
                        "tools": tools
                    }, ensure_ascii=False)

                elif func_name == "initialize_mcp_tools":
                    success = initialize_mcp_tools_simple()
                    return json.dumps({
                        "success": success
                    }, ensure_ascii=False)

                else:
                    return json.dumps({
                        "success": False,
                        "error": f"不支持的MCP工具方法: {func_name}"
                    }, ensure_ascii=False)

            # 检查是否是异步函数
            import asyncio
            if asyncio.iscoroutinefunction(func):
                # 如果是异步函数，创建新的事件循环来运行
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                return loop.run_until_complete(func(**args))
            else:
                # 同步函数直接调用
                return func(**args)
        except Exception as e:
            logger.error(f"Error calling tool '{tool_name}': {e}", exc_info=True)
            return f"Error executing tool: {e}"


class ResponseParser:
    """解析AI模型的UAP v1.1结构化响应"""

    def __init__(self):
        self.thought: str = ""
        self.tool_name: str = ""
        self.tool_args_json: str = ""
        self.to_user: str = ""
        self.suggestions: List[str] = []
        self.to_system: str = ""

    def parse(self, response: str) -> 'ResponseParser':
        """解析包含自定义XML标签的响应字符串"""
        logger.debug(f"Parsing AI response:\n{response}")

        self.thought = self._extract_tag_content(response, "thought")
        self.to_system = self._extract_tag_content(response, "to_system")

        user_content, self.suggestions = self._extract_user_and_suggestions(response)
        self.to_user = user_content

        self.tool_name, self.tool_args_json = self._extract_tool_call(response)

        if self.thought: logger.info(f"Parsed thought: '{self.thought[:50]}...'")
        if self.tool_name: logger.info(f"Parsed tool call: {self.tool_name}")
        if self.to_user: logger.info(f"Parsed user message: '{self.to_user[:50]}...'")
        if self.suggestions: logger.info(f"Parsed suggestions: {self.suggestions}")
        if self.to_system: logger.info(f"Parsed system command: '{self.to_system}'")

        return self

    @staticmethod
    def _extract_tag_content(text: str, tag: str, default: str = "") -> str:
        pattern = f"<{tag}>(.*?)</{tag}>"
        match = re.search(pattern, text, re.DOTALL)
        return match.group(1).strip() if match else default

    def _extract_user_and_suggestions(self, text: str) -> Tuple[str, List[str]]:
        user_block = self._extract_tag_content(text, "to_user")
        if not user_block:
            return "", []

        suggestions = re.findall(r"<建议>(.*?)</建议>", user_block, re.DOTALL)
        plain_user_text = re.sub(r"<建议>.*?</建议>", "", user_block).strip()

        return plain_user_text, suggestions

    def _extract_tool_call(self, text: str) -> Tuple[str, str]:
        tool_call_match = re.search(r'<tool_call name="([^"]+)">', text)
        if not tool_call_match:
            return "", ""

        tool_name = tool_call_match.group(1)
        args_content = self._extract_tag_content(text, "arguments")
        # print('tool_name',tool_name, args_content)
        return tool_name, args_content


class AgentRunner:
    """AI智能体运行器 v1.5: 引入工具结果摘要机制，防止上下文溢出"""

    def __init__(self, chat_api: ChatAPI, tool_registry: ToolRegistry):
        self.chat_api = chat_api
        self.tool_registry = tool_registry
        self.parser = ResponseParser()
        self.expert_prompts = self._load_expert_prompts()
        self.tool_registry.register(vision, "vision")

    def _load_expert_prompts(self) -> Dict[str, str]:
        """从包内的 prompts 目录加载所有专家角色卡。"""
        prompts = {}
        prompt_package = 'pyagent.prompts'  # 指向 prompts 模块
        try:
            # 使用 pkgutil 来安全地遍历包内资源
            for importer, modname, ispkg in pkgutil.iter_modules(
                    [os.path.dirname(__import__(prompt_package.replace('.', '/')).__file__)]):
                if modname.endswith("_prompt"):
                    role_name = modname.replace("_prompt", "")
                    # 使用 pkgutil.get_data 读取包内文件
                    file_content = pkgutil.get_data(prompt_package, f"{modname}.md")
                    if file_content:
                        prompts[role_name] = file_content.decode('utf-8')
                        logger.info(f"Loaded expert prompt: '{role_name}'")
        except Exception as e:
            logger.error(f"Failed to load prompts from package '{prompt_package}': {e}", exc_info=True)
        return prompts

    def _select_expert_prompt(self, user_query: str) -> str:
        """根据用户问题，动态选择一个最合适的专家角色 Prompt。"""
        # 定义关键词与专家角色的映射关系
        # 键是专家角色名（与文件名对应），值是触发关键词列表
        role_keywords = {
            "software_engineer": ["代码", "bug", "修复", "测试", "开发", "程序", "重构", "实现"],
            "news_analyst": ["新闻", "研究", "分析", "总结", "报告", "调查", "信息", "简报"]
        }

        query_lower = user_query.lower()
        for role, keywords in role_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                logger.info(f"Expert role matched: '{role}'. Loading corresponding prompt.")
                return self.expert_prompts.get(role, "")

        logger.info("No specific expert prompt matched. Using 'general_problem_solver' as default.")
        return self.expert_prompts.get("general_problem_solver", "")

    def _get_search_strategy_prompt(self) -> str:
        """获取搜索框交互策略提示"""
        try:
            from .config.search_strategy import get_search_strategy_prompt
            return get_search_strategy_prompt()
        except ImportError:
            logger.warning("搜索框交互策略模块未找到，使用默认提示")
            return """
当你需要进行搜索框交互操作时，特别是遇到"element not interactable"错误时，请使用以下策略：
1. 使用XPath点击搜索框激活：call_mcp_tool_simple('browser-mcp', 'browser-click', xpath='//*[@id="kw"]')
2. 使用JavaScript输入文本：call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript', script='document.getElementById("kw").value="搜索文本";')
3. 点击搜索按钮：call_mcp_tool_simple('browser-mcp', 'browser-click', xpath='//*[@id="su"]')
"""

    def _get_intelligent_browser_prompt(self) -> str:
        """获取智能浏览器交互范式提示"""
        try:
            from .config.browser_interaction_paradigm import get_intelligent_browser_prompt
            return get_intelligent_browser_prompt()
        except ImportError:
            logger.warning("智能浏览器交互范式模块未找到，使用默认提示")
            return """
## 智能浏览器交互范式

当你需要进行浏览器交互操作时，请遵循"分析-选择-操作"的通用范式：

### 核心流程：
1. **页面加载**: 导航到目标URL并等待页面完全加载
2. **元素发现**: 获取页面所有可交互元素并分析特征
3. **策略选择**: 根据分析结果选择最佳定位策略
4. **元素验证**: 验证元素存在性和可交互性
5. **执行交互**: 使用最佳策略执行操作
6. **结果验证**: 确认操作是否成功

### 关键原则：
- 不要使用硬编码XPath，先分析页面结构
- 优先选择有明确ID的元素
- 失败时尝试多种定位策略
- 使用JavaScript绕过交互限制
"""

    def _summarize_tool_result(self, tool_name: str, result: Any) -> str:
        """根据工具名称和结果，生成一个简洁的摘要。"""
        summary = f"[{str(datetime.now()).split('.')[0]}] 工具 '{tool_name}' 执行成功。[result]:{result}"
        if isinstance(result, str) and result.startswith("Error"):
            return f"工具 '{tool_name}' 执行失败: {result}"

        if tool_name == "filesystem.list_directory":
            if isinstance(result, list):
                summary += f"[filesystem.list_directory]列出了 {len(result)} 个文件/目录。"
        elif tool_name == "filesystem.read_file":
            if isinstance(result, str):
                summary += f"[filesystem.read_file]成功读取了文件，内容长度约为 {len(result)} 字符。"
        elif tool_name == "filesystem.write_file":
            summary = f"[filesystem.write_file]成功将内容写入到文件 （'{result}'）"  # Simplified
        elif tool_name == "development.start_execution":
            if isinstance(result, dict) and "task_id" in result:
                summary += f"[development.start_execution]任务已启动，任务ID: {result['task_id']}。"

        # 对于其他工具或复杂结果，可以返回一个通用成功消息
        # 避免将巨大的、不可预测的JSON对象注入上下文
        return summary

    def _check_for_image_path(self) -> Optional[str]:
        """检查是否存在 img_path.txt 文件，如果存在则读取路径并清空文件。"""
        if os.path.exists("img_path.txt"):
            try:
                with open("img_path.txt", "r", encoding="utf-8") as f:
                    path = f.read().strip()
                
                # 清空文件，确保图片只使用一次
                with open("img_path.txt", "w", encoding="utf-8") as f:
                    f.write("")
                    
                if path:
                    logger.info(f"从 img_path.txt 加载图片路径: {path}")
                    return path
            except Exception as e:
                logger.error(f"读取或清空 img_path.txt 时出错: {e}", exc_info=True)
        return None

    def run(self, initial_user_query: str, max_turns: int = 30000):
        """启动并运行智能体，处理用户查询。"""
        logger.info(f"--- 启动新的智能体运行，查询: '{initial_user_query}' ---")

        current_input = f"用户输入: {initial_user_query}"
        
        # --- 动态 Prompt 注入 ---
        base_system_prompt = self.chat_api.get_system_prompt()
        expert_prompt_card = self._select_expert_prompt(initial_user_query)
        tool_descriptions = self.tool_registry.generate_tool_descriptions()

        # 添加搜索框交互策略提示
        search_strategy_prompt = self._get_search_strategy_prompt()

        # 添加智能浏览器交互范式提示
        intelligent_browser_prompt = self._get_intelligent_browser_prompt()

        prompt_with_expert = base_system_prompt.replace("{{EXPERT_ROLE_CARD}}", expert_prompt_card)
        prompt_with_tool = prompt_with_expert.replace("{{TOOL_DESCRIPTIONS}}", tool_descriptions)
        prompt_with_search = prompt_with_tool.replace("{{SEARCH_STRATEGY}}", search_strategy_prompt)
        final_system_prompt = prompt_with_search.replace("{{INTELLIGENT_BROWSER}}", intelligent_browser_prompt)
        self.chat_api.update_system_prompt(final_system_prompt)
        logger.info("Final system prompt constructed and updated.")

        for turn in range(max_turns):
            logger.info(f"--- Turn {turn + 1}/{max_turns} ---")

            # 在每一轮开始时检查是否有图片需要发送
            current_image_path = self._check_for_image_path()

            parsed_response = None
            max_retries = 2

            for attempt in range(max_retries):
                # 将图片路径（如果存在）传递给 chat 方法
                ai_response_str = self.chat_api.chat(current_input, image_path=current_image_path)
                
                if ai_response_str and ai_response_str.strip():
                    try:
                        print('ai_response_str', ai_response_str)
                    except UnicodeEncodeError as e:
                        print(f"[System Error] Encountered UnicodeEncodeError: {e}")
                    parsed_response = self.parser.parse(ai_response_str)
                    if parsed_response.tool_name or parsed_response.to_user or parsed_response.to_system:
                        break

                logger.warning(f"Invalid or empty AI response on attempt {attempt + 1}/{max_retries}. Retrying...")
                time.sleep(1)
                parsed_response = None

            if not parsed_response:
                logger.error("AI failed to provide a valid action after multiple retries. Ending run.")
                print("[System Error] AI failed to provide a valid action.")
                break

            if parsed_response.tool_name:
                try:
                    result = self.tool_registry.call(parsed_response.tool_name, parsed_response.tool_args_json)
                    current_input = self._summarize_tool_result(parsed_response.tool_name, result)
                except Exception as e:
                    current_input = f"工具执行失败: {str(e)}"
                if len(current_input)>100:
                    sys_input = current_input[:50] + "..." +current_input[-50:]
                else:
                    sys_input = current_input
                logger.info(f"Agent action: Executed tool. Next input: '{sys_input}")

            elif parsed_response.to_user:
                print("\n" + "=" * 25 + " AI 回复 " + "=" * 25)
                print(parsed_response.to_user)
                if parsed_response.suggestions:
                    print("\n--- 请选择一个操作 ---")
                    for i, sug in enumerate(parsed_response.suggestions, 1):
                        print(f"{i}. {sug}")
                print("=" * 57)

                user_response = input("\n您的回复 (或直接按 Enter 结束): ")
                if not user_response.strip():
                    logger.info("User ended conversation. Stopping run.")
                    break
                current_input = f"用户回复: {user_response}"
                logger.info("Agent action: Interacted with user.")

            elif parsed_response.to_system:
                logger.info(f"Agent action: Received system command: {parsed_response.to_system}")
                if parsed_response.to_system in ["task_complete", "task_failed"]:
                    logger.info(f"--- Agent signals {parsed_response.to_system}. Ending run. ---")
                    break
            else:
                logger.error("AI response did not contain a valid action. Ending run.")
                print("[System Error] AI did not provide a valid next action.")
                break
        else:
            logger.warning(f"--- Agent run reached max turns ({max_turns}). Ending. ---")
            print(f"[System Warning] Reached max turns ({max_turns}).")


if __name__ == "__main__":
    # --- 依赖项初始化 ---
    api_key = "sk-xxx"
    base_url = "https://api.deepseek.com"
    model_name = "deepseek-reasoner"

    try:
        with open("system_prompt.md", "r", encoding="utf-8") as f:
            base_system_prompt_content = f.read()
    except FileNotFoundError:
        logger.error("错误: 'system_prompt.md' 未找到。")
        exit(1)

    # --- 交互式历史加载 ---
    history_topic = input("请输入对话主题（如果留空，将自动生成）: ").strip()

    # --- 模型能力检测 ---
    is_vision_model = any(keyword in model_name.lower() for keyword in ["vision", "vl"])
    if is_vision_model:
        logger.info(f"检测到视觉模型 '{model_name}'，已启用图像处理功能。")

    chat_api_instance = ChatAPI(
        api_key=api_key,
        base_url=base_url,
        model=model_name,
        prompt=base_system_prompt_content,
        load_his=history_topic,
        is_img_model=is_vision_model  # 传递模型能力标志
    )

    tool_registry_instance = ToolRegistry()
    # 在此注册工具集
    # from pyagent.tools import filesystem
    # tool_registry_instance.register(filesystem, "filesystem")

    agent = AgentRunner(chat_api_instance, tool_registry_instance)

    # --- 启动智能体 ---
    # 如果是新的对话，获取初始查询
    if not chat_api_instance.history_file or not os.path.exists(chat_api_instance.history_file):
        initial_query = input("您好！有什么可以帮助您的？\n> ")
    else:
        # 如果加载了历史，直接继续
        initial_query = input("已加载历史记录。请继续输入：\n> ")


    agent.run(initial_query)
