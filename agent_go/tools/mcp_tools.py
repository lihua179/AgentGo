# -*- coding: utf-8 -*-
"""
MCP工具模块
为AgentGo智能体提供MCP服务调用能力
"""

import asyncio
import json
import logging
import os
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from .mcp_client import MCPManager, get_mcp_manager

# 获取全局logger
logger = logging.getLogger(__name__)

# 全局MCP管理器实例
mcp_manager = get_mcp_manager()


@dataclass
class MCPToolCall:
    """MCP工具调用请求"""
    server_name: str
    tool_name: str
    arguments: Dict[str, Any]


class MCPTools:
    """
    MCP工具集
    提供统一的MCP服务调用接口
    """

    def __init__(self):
        """初始化MCP工具集"""
        self.initialized = False
        logger.info("MCP工具集初始化")

    def load_config(self, config_path: str = None) -> Dict[str, Dict[str, Any]]:
        """
        从配置文件加载MCP服务器配置

        Args:
            config_path: 配置文件路径，如果为None则使用默认路径

        Returns:
            Dict[str, Dict[str, Any]]: 服务器配置字典
        """
        if config_path is None:
            # 使用相对于当前文件的默认配置路径
            current_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(current_dir, "..", "..", "mcp_config.json")

        try:
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)

                logger.info(f"从配置文件加载MCP配置: {config_path}")

                # 过滤出启用的服务器
                servers_config = {}
                for server_name, server_config in config.get("mcp_servers", {}).items():
                    if server_config.get("enabled", True):  # 默认启用
                        servers_config[server_name] = server_config

                logger.info(f"已启用的MCP服务器: {list(servers_config.keys())}")
                return servers_config
            else:
                logger.warning(f"MCP配置文件不存在: {config_path}，使用默认配置")
                return DEFAULT_MCP_SERVERS

        except Exception as e:
            logger.error(f"加载MCP配置文件失败: {e}", exc_info=True)
            return DEFAULT_MCP_SERVERS

    async def initialize(self, servers_config: Dict[str, Dict[str, Any]] = None) -> bool:
        """
        初始化MCP服务器配置

        Args:
            servers_config: MCP服务器配置字典，如果为None则从配置文件加载

        Returns:
            bool: 初始化是否成功
        """
        try:
            global mcp_manager
            # 如果没有提供配置，则从配置文件加载
            if servers_config is None:
                servers_config = self.load_config()

            logger.info("开始初始化MCP服务器配置")

            # 注册所有MCP服务器
            for server_name, config in servers_config.items():
                command = config.get("command")
                args = config.get("args", [])
                env = config.get("env", {})

                if not command:
                    logger.error(f"服务器配置缺少command: {server_name}")
                    continue

                # 注册服务器到管理器
                success = mcp_manager.register_server(server_name, command, args, env)
                if not success:
                    logger.error(f"注册MCP服务器失败: {server_name}")
                    continue

                # 初始化服务器连接
                init_success = await mcp_manager.initialize_server(server_name)
                if not init_success:
                    logger.error(f"初始化MCP服务器失败: {server_name}")
                    continue

                logger.info(f"MCP服务器初始化成功: {server_name}")

            self.initialized = True
            logger.info("MCP工具集初始化完成")
            return True

        except Exception as e:
            logger.error(f"MCP工具集初始化失败: {e}", exc_info=True)
            return False

    def list_mcp_servers(self) -> List[str]:
        """
        列出所有已注册的MCP服务器

        Returns:
            List[str]: 服务器名称列表
        """
        global mcp_manager
        return mcp_manager.get_server_names()

    def list_mcp_tools(self, server_name: str = None) -> Dict[str, List[str]]:
        """
        列出MCP服务器提供的工具

        Args:
            server_name: 指定服务器名称，如果为None则返回所有服务器的工具

        Returns:
            Dict[str, List[str]]: 工具列表，格式为 {服务器名: [工具名列表]}
        """
        global mcp_manager
        available_tools = mcp_manager.get_available_tools(server_name)
        result = {}

        for server, tools in available_tools.items():
            result[server] = [tool.name for tool in tools]

        return result

    async def call_mcp_tool(self, server_name: str, tool_name: str, **kwargs) -> str:
        """
        调用指定的MCP工具

        Args:
            server_name: MCP服务器名称
            tool_name: 工具名称
            **kwargs: 工具参数

        Returns:
            str: 工具执行结果（JSON格式）
        """
        try:
            logger.info(f"调用MCP工具: {server_name}.{tool_name} 参数: {kwargs}")

            global mcp_manager
            # 调用MCP工具
            result = await mcp_manager.call_tool(server_name, tool_name, kwargs)

            if result.is_error:
                error_msg = f"MCP工具调用失败: {result.error_message}"
                logger.error(error_msg)
                return json.dumps({
                    "success": False,
                    "error": error_msg
                }, ensure_ascii=False)

            # 返回成功结果
            return json.dumps({
                "success": True,
                "content": result.content
            }, ensure_ascii=False)

        except Exception as e:
            error_msg = f"调用MCP工具异常: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return json.dumps({
                "success": False,
                "error": error_msg
            }, ensure_ascii=False)

    async def close_all(self):
        """关闭所有MCP连接"""
        try:
            await mcp_manager.close_all()
            logger.info("所有MCP连接已关闭")
        except Exception as e:
            logger.error(f"关闭MCP连接失败: {e}", exc_info=True)


# 默认MCP服务器配置
DEFAULT_MCP_SERVERS = {
    "browser-mcp": {
        "command": "python",
        "args": ["C:/Work2024/aaaaai/claude_code/ai_task01/mcp_browser_server/server_complete.py"],
        "env": {
            "PYTHONPATH": "C:/Work2024/aaaaai/claude_code/ai_task01/mcp_demo;C:/Work2024/aaaaai/claude_code/ai_task01/mcp_browser_server"
        }
    }
}

# 创建全局MCP工具实例
mcp_tools = MCPTools()


# 便捷函数
async def initialize_mcp_tools(servers_config: Dict[str, Dict[str, Any]] = None) -> bool:
    """
    初始化MCP工具的便捷函数

    Args:
        servers_config: MCP服务器配置，如果为None则使用默认配置

    Returns:
        bool: 初始化是否成功
    """
    config = servers_config or DEFAULT_MCP_SERVERS
    return await mcp_tools.initialize(config)


async def call_mcp_tool(server_name: str, tool_name: str, **kwargs) -> str:
    """
    调用MCP工具的便捷函数

    Args:
        server_name: MCP服务器名称
        tool_name: 工具名称
        **kwargs: 工具参数

    Returns:
        str: 工具执行结果（JSON格式）
    """
    return await mcp_tools.call_mcp_tool(server_name, tool_name, **kwargs)


def list_mcp_servers() -> List[str]:
    """
    列出所有MCP服务器的便捷函数

    Returns:
        List[str]: 服务器名称列表
    """
    return mcp_tools.list_mcp_servers()


def list_mcp_tools(server_name: str = None) -> Dict[str, List[str]]:
    """
    列出MCP工具的便捷函数

    Args:
        server_name: 指定服务器名称，如果为None则返回所有服务器的工具

    Returns:
        Dict[str, List[str]]: 工具列表
    """
    return mcp_tools.list_mcp_tools(server_name)


# MCP工具集应该只提供通用的抽象接口，具体工具由智能体动态发现