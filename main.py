# -*- coding: utf-8 -*-
"""
@author: Cline
@file: mermaid_tool.py
@time: 2025/7/29 agent_go:30
@describe: AI 智能体系统运行入口
"""
import os
from agent_go.tool import logger, setup_logging
from agent_go.chat_api import ChatAPI
from agent_go.agent_runner import AgentRunner, ToolRegistry
from agent_go.tools import system, filesystem, api_browser, api_process, vision, sequential_think, mcp_tools
#
def load_system_prompt() -> str:
    """从文件加载系统指令"""
    prompt_path = os.path.join(os.path.dirname(__file__), "system_prompt.md")
    try:
        with open(prompt_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        logger.error(f"System prompt file not found at: {prompt_path}")
        return "You are a helpful assistant."  # Fallback prompt


def main():
    """
    主函数：初始化并运行 AI 智能体
    """
    # 1. 初始化日志记录
    setup_logging(logger)
    logger.info("=========================================")
    logger.info("===      AI Agent System Starting     ===")
    logger.info("=========================================")

    # 2. 加载系统指令
    system_prompt = load_system_prompt()
    API_KEY = "xxx"  # 请替换为您的有效 API Key
    BASE_URL = "https://open.bigmodel.cn/api/coding/paas/v4"
    MODEL_NAME = "glm-4.5"

    # 3. 初始化对话 API
    chat_api = ChatAPI(
        api_key=API_KEY,
        base_url=BASE_URL,
        model=MODEL_NAME,
        prompt=system_prompt,
        token_max=128000,  # 为上下文保留合理的 token 数量
        load_his='task001'  # 为这次任务添加主题名，同时也作为历史对话文件名，如果文件存在，则加载历史对话，否则当作新的一次对话
    )

    # 3.1. 初始化MCP服务器（使用简化同步调用）
    try:
        logger.info("开始初始化MCP服务器...")
        from agent_go.tools.mcp_simple_sync import initialize_mcp_tools_simple, list_mcp_servers_simple, list_mcp_tools_simple

        mcp_init_success = initialize_mcp_tools_simple()
        if mcp_init_success:
            logger.info("MCP服务器初始化成功")
            # 列出可用的MCP服务器和工具
            servers = list_mcp_servers_simple()
            logger.info(f"已注册的MCP服务器: {servers}")

            tools = list_mcp_tools_simple()
            for server, tool_list in tools.items():
                logger.info(f"服务器 '{server}' 提供的工具: {tool_list}")
        else:
            logger.warning("MCP服务器初始化失败，将使用本地工具")
    except Exception as e:
        logger.error(f"MCP服务器初始化异常: {e}")

    # 4. 初始化并注册工具
    tool_registry = ToolRegistry()
    # tool_registry.register(websearch, "websearch")
    tool_registry.register(system, "system")  # 注册新的 system 工具集
    tool_registry.register(filesystem, "filesystem")  # 注册文件系统工具集
    # tool_registry.register(api_browser, "api_browser")  # 注册文件系统工具集
    # tool_registry.register(api_process, "api_process")
    tool_registry.register(vision, "vision")
    # tool_registry.register(sequential_think, "sequential_think")
    tool_registry.register(mcp_tools, "mcp_tools")  # 注册MCP工具集
    # 如果有其他工具集，在这里继续注册
    # tool_registry.register(database_tools, "database")

    # 5. 初始化智能体运行器
    agent = AgentRunner(chat_api, tool_registry)
    initial_query = fr"请帮我使用MCP功能完成以下任务：\n1. 首先查看有哪些MCP服务器可用\n2. 查看浏览器服务器提供哪些工具\n3. 启动浏览器并访问必应首页\n通过xpath的方式锁定输入框和点击框来定位元素，然后搜索今日天气\n5. 将截图保存到当前目录"

    print("=" * 50)
    print(f"User Query: {initial_query}")
    print("=" * 50)
    # 6. 生成动态的工具描述
    tool_descriptions = tool_registry.generate_tool_descriptions()
    logger.info("Dynamically generated tool descriptions:\n" + tool_descriptions)
    # 7. 更新 ChatAPI 的系统指令，注入工具描述
    # 这是为了确保初始的prompt模板被正确填充
    final_system_prompt = system_prompt.replace("{{TOOL_DESCRIPTIONS}}", tool_descriptions)
    chat_api.update_system_prompt(final_system_prompt)
    # 8. 启动智能体
    try:
        # 注意：在新的架构中，AgentRunner 内部会处理工具描述的传递
        agent.run(initial_user_query=initial_query)
    except Exception as e:
        logger.critical(f"An unexpected error occurred during agent run: {e}", exc_info=True)
        print(f"\n[System Cri")


if __name__ == '__main__':
    main()
