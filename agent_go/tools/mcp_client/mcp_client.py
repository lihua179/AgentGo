# -*- coding: utf-8 -*-
"""
MCP客户端模块
为AgentGo智能体提供MCP服务调用能力
"""

import asyncio
import json
import logging
import subprocess
import sys
import os
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import threading
import time

from agent_go.tool import logger

@dataclass
class MCPTool:
    """MCP工具定义"""
    name: str
    description: str
    input_schema: Dict[str, Any]

@dataclass
class MCPToolCall:
    """MCP工具调用"""
    name: str
    arguments: Dict[str, Any]
    call_id: str

@dataclass
class MCPToolResult:
    """MCP工具调用结果"""
    content: List[Dict[str, Any]]
    is_error: bool = False
    error_message: str = ""

class MCPClient:
    """MCP客户端实现"""

    def __init__(self, server_name: str, command: str, args: List[str], env: Dict[str, str] = None):
        """
        初始化MCP客户端

        Args:
            server_name: MCP服务器名称
            command: 启动命令
            args: 命令参数
            env: 环境变量
        """
        self.server_name = server_name
        self.command = command
        self.args = args
        self.env = env or {}
        self.process = None
        self.tools: List[MCPTool] = []
        self.initialized = False
        self.request_id = 0
        self.executor = ThreadPoolExecutor(max_workers=4)

        logger.info(f"MCP客户端初始化: {server_name}")

    async def initialize(self) -> bool:
        """初始化MCP连接"""
        try:
            logger.info(f"正在初始化MCP服务器: {self.server_name}")

            # 设置环境变量
            env = os.environ.copy()
            env.update(self.env)

            # 启动MCP服务器进程
            self.process = await asyncio.create_subprocess_exec(
                self.command,
                *self.args,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env
            )

            # 发送初始化请求
            init_request = {
                "jsonrpc": "2.0",
                "id": self._get_next_id(),
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {
                        "name": "AgentGo-MCP-Client",
                        "version": "1.0.0"
                    }
                }
            }

            response = await self._send_request(init_request)

            if response and "result" in response:
                logger.info(f"MCP服务器初始化成功: {self.server_name}")

                # 发送initialized通知
                initialized_notification = {
                    "jsonrpc": "2.0",
                    "method": "notifications/initialized",
                    "params": {}
                }
                await self._send_notification(initialized_notification)

                # 获取工具列表
                await self._load_tools()
                self.initialized = True
                return True
            else:
                logger.error(f"MCP服务器初始化失败: {response}")
                return False

        except Exception as e:
            logger.error(f"MCP客户端初始化失败: {e}")
            return False

    async def _load_tools(self):
        """加载工具列表"""
        try:
            tools_request = {
                "jsonrpc": "2.0",
                "id": self._get_next_id(),
                "method": "tools/list",
                "params": {}
            }

            response = await self._send_request(tools_request)

            if response and "result" in response and "tools" in response["result"]:
                self.tools = []
                for tool_data in response["result"]["tools"]:
                    tool = MCPTool(
                        name=tool_data["name"],
                        description=tool_data["description"],
                        input_schema=tool_data["inputSchema"]
                    )
                    self.tools.append(tool)

                logger.info(f"加载了 {len(self.tools)} 个MCP工具")
                for tool in self.tools:
                    logger.debug(f"  - {tool.name}: {tool.description}")
            else:
                logger.error("获取工具列表失败")

        except Exception as e:
            logger.error(f"加载工具列表失败: {e}")

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """
        调用MCP工具

        Args:
            tool_name: 工具名称
            arguments: 工具参数

        Returns:
            MCPToolResult: 调用结果
        """
        if not self.initialized:
            logger.error("MCP客户端未初始化")
            return MCPToolResult(
                content=[],
                is_error=True,
                error_message="MCP客户端未初始化"
            )

        try:
            logger.info(f"调用MCP工具: {tool_name} 参数: {arguments}")

            tool_request = {
                "jsonrpc": "2.0",
                "id": self._get_next_id(),
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                }
            }

            response = await self._send_request(tool_request)

            if response and "result" in response:
                content = response["result"].get("content", [])
                return MCPToolResult(content=content)
            elif response and "error" in response:
                error = response["error"]
                return MCPToolResult(
                    content=[],
                    is_error=True,
                    error_message=error.get("message", "未知错误")
                )
            else:
                return MCPToolResult(
                    content=[],
                    is_error=True,
                    error_message="工具调用失败"
                )

        except Exception as e:
            logger.error(f"调用MCP工具失败: {e}")
            return MCPToolResult(
                content=[],
                is_error=True,
                error_message=str(e)
            )

    async def _send_notification(self, notification: Dict[str, Any]):
        """发送通知到MCP服务器（不需要响应）"""
        try:
            if not self.process or self.process.stdin is None:
                logger.error("MCP服务器进程未启动")
                return

            # 发送通知
            notification_json = json.dumps(notification, ensure_ascii=False)
            self.process.stdin.write(notification_json.encode('utf-8'))
            self.process.stdin.write(b'\n')
            await self.process.stdin.drain()

        except Exception as e:
            logger.error(f"发送通知失败: {e}")

    async def _send_request(self, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """发送请求到MCP服务器"""
        try:
            if not self.process or self.process.stdin is None:
                logger.error("MCP服务器进程未启动")
                return None

            # 发送请求
            request_json = json.dumps(request, ensure_ascii=False)
            self.process.stdin.write(request_json.encode('utf-8'))
            self.process.stdin.write(b'\n')
            await self.process.stdin.drain()

            # 读取响应
            response_line = await self.process.stdout.readline()
            if response_line:
                response = json.loads(response_line.decode('utf-8').strip())
                return response
            else:
                logger.error("未收到响应")
                return None

        except Exception as e:
            logger.error(f"发送请求失败: {e}")
            return None

    def _get_next_id(self) -> int:
        """获取下一个请求ID"""
        self.request_id += 1
        return self.request_id

    def get_tools(self) -> List[MCPTool]:
        """获取可用工具列表"""
        return self.tools

    def get_tool(self, tool_name: str) -> Optional[MCPTool]:
        """获取指定工具"""
        for tool in self.tools:
            if tool.name == tool_name:
                return tool
        return None

    async def close(self):
        """关闭MCP连接"""
        try:
            if self.process:
                # 发送关闭请求
                close_request = {
                    "jsonrpc": "2.0",
                    "id": self._get_next_id(),
                    "method": "exit"
                }
                await self._send_request(close_request)

                # 关闭进程
                self.process.terminate()
                await self.process.wait()

                logger.info(f"MCP连接已关闭: {self.server_name}")

        except Exception as e:
            logger.error(f"关闭MCP连接失败: {e}")
        finally:
            self.process = None
            self.initialized = False

    def __del__(self):
        """析构函数"""
        if self.process:
            try:
                self.process.terminate()
                self.process.wait()
            except:
                pass


class MCPManager:
    """MCP管理器 - 管理多个MCP客户端"""

    def __init__(self):
        self.clients: Dict[str, MCPClient] = {}
        self.lock = threading.Lock()
        logger.info("MCP管理器初始化")

    def register_server(self, name: str, command: str, args: List[str], env: Dict[str, str] = None) -> bool:
        """
        注册MCP服务器

        Args:
            name: 服务器名称
            command: 启动命令
            args: 命令参数
            env: 环境变量

        Returns:
            bool: 注册是否成功
        """
        with self.lock:
            if name in self.clients:
                logger.warning(f"MCP服务器已存在: {name}")
                return False

            try:
                client = MCPClient(name, command, args, env)
                self.clients[name] = client
                logger.info(f"MCP服务器注册成功: {name}")
                return True
            except Exception as e:
                logger.error(f"MCP服务器注册失败: {name}, 错误: {e}")
                return False

    async def initialize_server(self, name: str) -> bool:
        """初始化指定的MCP服务器"""
        with self.lock:
            client = self.clients.get(name)
            if not client:
                logger.error(f"MCP服务器不存在: {name}")
                return False

            if client.initialized:
                logger.info(f"MCP服务器已初始化: {name}")
                return True

            try:
                success = await client.initialize()
                if success:
                    logger.info(f"MCP服务器初始化成功: {name}")
                else:
                    logger.error(f"MCP服务器初始化失败: {name}")
                return success
            except Exception as e:
                logger.error(f"MCP服务器初始化失败: {name}, 错误: {e}")
                return False

    async def call_tool(self, server_name: str, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """
        调用指定服务器的工具

        Args:
            server_name: 服务器名称
            tool_name: 工具名称
            arguments: 工具参数

        Returns:
            MCPToolResult: 调用结果
        """
        client = self.clients.get(server_name)
        if not client:
            logger.error(f"MCP服务器不存在: {server_name}")
            return MCPToolResult(
                content=[],
                is_error=True,
                error_message=f"MCP服务器不存在: {server_name}"
            )

        if not client.initialized:
            logger.warning(f"MCP服务器未初始化，正在初始化: {server_name}")
            success = await self.initialize_server(server_name)
            if not success:
                return MCPToolResult(
                    content=[],
                    is_error=True,
                    error_message=f"MCP服务器初始化失败: {server_name}"
                )

        return await client.call_tool(tool_name, arguments)

    def get_available_tools(self, server_name: str = None) -> Dict[str, List[MCPTool]]:
        """
        获取可用工具列表

        Args:
            server_name: 指定服务器名称，如果为None则返回所有服务器的工具

        Returns:
            Dict[str, List[MCPTool]]: 工具列表
        """
        tools = {}

        with self.lock:
            if server_name:
                client = self.clients.get(server_name)
                if client and client.initialized:
                    tools[server_name] = client.get_tools()
            else:
                for name, client in self.clients.items():
                    if client.initialized:
                        tools[name] = client.get_tools()

        return tools

    async def close_server(self, name: str):
        """关闭指定的MCP服务器"""
        with self.lock:
            client = self.clients.get(name)
            if client:
                await client.close()
                logger.info(f"MCP服务器已关闭: {name}")

    async def close_all(self):
        """关闭所有MCP服务器"""
        with self.lock:
            tasks = []
            for name, client in self.clients.items():
                tasks.append(client.close())

            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

            logger.info("所有MCP服务器已关闭")

    def get_server_names(self) -> List[str]:
        """获取所有已注册的服务器名称"""
        with self.lock:
            return list(self.clients.keys())


# 全局MCP管理器实例
mcp_manager = MCPManager()


async def initialize_mcp_servers(servers_config: Dict[str, Dict[str, Any]]) -> bool:
    """
    初始化MCP服务器配置

    Args:
        servers_config: 服务器配置字典

    Returns:
        bool: 初始化是否成功
    """
    try:
        for server_name, config in servers_config.items():
            command = config.get("command")
            args = config.get("args", [])
            env = config.get("env", {})

            if not command:
                logger.error(f"服务器配置缺少command: {server_name}")
                continue

            # 注册服务器
            success = mcp_manager.register_server(server_name, command, args, env)
            if not success:
                logger.error(f"注册MCP服务器失败: {server_name}")
                continue

            # 初始化服务器
            init_success = await mcp_manager.initialize_server(server_name)
            if not init_success:
                logger.error(f"初始化MCP服务器失败: {server_name}")
                continue

        logger.info("MCP服务器配置初始化完成")
        return True

    except Exception as e:
        logger.error(f"初始化MCP服务器配置失败: {e}")
        return False


def get_mcp_manager() -> MCPManager:
    """获取全局MCP管理器实例"""
    return mcp_manager