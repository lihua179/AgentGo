# -*- coding: utf-8 -*-
"""
MCP同步包装器
为智能体提供同步的MCP工具调用接口，解决异步调用问题
"""

import asyncio
import json
import logging
import threading
import time
from typing import Dict, Any, List, Optional
from contextlib import contextmanager
from dataclasses import dataclass

from .mcp_tools import MCPTools, mcp_tools
from .mcp_client.mcp_client import MCPManager, get_mcp_manager

logger = logging.getLogger(__name__)

@dataclass
class MCPSession:
    """MCP会话，管理一个独立的MCP实例"""
    session_id: str
    tools: MCPTools
    manager: MCPManager
    initialized: bool = False
    last_used: float = 0.0

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.tools = MCPTools()
        self.manager = MCPManager()
        self.initialized = False
        self.last_used = time.time()

class MCPSyncWrapper:
    """MCP同步包装器"""

    def __init__(self):
        self._current_session: Optional[MCPSession] = None
        self._session_lock = threading.RLock()
        self._session_timeout = 300  # 5分钟超时

    @contextmanager
    def get_session(self) -> MCPSession:
        """获取或创建MCP会话"""
        with self._session_lock:
            # 检查当前会话是否有效
            if (self._current_session is None or
                not self._current_session.initialized or
                time.time() - self._current_session.last_used > self._session_timeout):

                # 创建新会话
                if self._current_session:
                    try:
                        asyncio.run(self._cleanup_session(self._current_session))
                    except:
                        pass

                self._current_session = self._create_session()

            # 更新使用时间
            self._current_session.last_used = time.time()
            yield self._current_session

    def _create_session(self) -> MCPSession:
        """创建新的MCP会话"""
        session_id = f"session_{int(time.time() * 1000)}"
        session = MCPSession(session_id)

        try:
            # 在新的事件循环中初始化
            async def init_session():
                # 加载配置
                config = session.tools.load_config()

                # 注册服务器
                for server_name, server_config in config.items():
                    command = server_config.get("command")
                    args = server_config.get("args", [])
                    env = server_config.get("env", {})

                    if command:
                        session.manager.register_server(server_name, command, args, env)

                        # 初始化服务器
                        await session.manager.initialize_server(server_name)

                session.initialized = True
                return session

            # 运行初始化
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                session = loop.run_until_complete(init_session())
                logger.info(f"MCP会话创建成功: {session_id}")
                return session
            finally:
                loop.close()

        except Exception as e:
            logger.error(f"MCP会话创建失败: {e}")
            # 返回未初始化的会话，让后续调用能够继续
            return session

    async def _cleanup_session(self, session: MCPSession):
        """清理会话"""
        try:
            await session.manager.close_all()
            logger.info(f"MCP会话已清理: {session.session_id}")
        except Exception as e:
            logger.error(f"清理MCP会话失败: {e}")

    def list_mcp_servers(self) -> List[str]:
        """列出MCP服务器（同步接口）"""
        try:
            with self.get_session() as session:
                if not session.initialized:
                    logger.warning("MCP会话未初始化")
                    return []

                return session.manager.get_server_names()
        except Exception as e:
            logger.error(f"列出MCP服务器失败: {e}")
            return []

    def list_mcp_tools(self, server_name: str = None) -> Dict[str, List[str]]:
        """列出MCP工具（同步接口）"""
        try:
            with self.get_session() as session:
                if not session.initialized:
                    logger.warning("MCP会话未初始化")
                    return {}

                available_tools = session.manager.get_available_tools(server_name)
                result = {}

                for server, tools in available_tools.items():
                    result[server] = [tool.name for tool in tools]

                return result
        except Exception as e:
            logger.error(f"列出MCP工具失败: {e}")
            return {}

    def call_mcp_tool(self, server_name: str, tool_name: str, **kwargs) -> str:
        """调用MCP工具（同步接口）"""
        try:
            with self.get_session() as session:
                if not session.initialized:
                    # 尝试重新初始化
                    logger.warning("MCP会话未初始化，尝试重新初始化...")
                    try:
                        async def reinit():
                            config = session.tools.load_config()
                            for server, config in config.items():
                                command = config.get("command")
                                args = config.get("args", [])
                                env = config.get("env", {})
                                if command:
                                    session.manager.register_server(server, command, args, env)
                                    await session.manager.initialize_server(server)
                            session.initialized = True

                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        try:
                            loop.run_until_complete(reinit())
                        finally:
                            loop.close()
                    except Exception as e:
                        logger.error(f"重新初始化MCP会话失败: {e}")
                        return json.dumps({
                            "success": False,
                            "error": f"MCP会话初始化失败: {e}"
                        }, ensure_ascii=False)

                # 调用工具
                async def call_tool():
                    result = await session.manager.call_tool(server_name, tool_name, kwargs)

                    if result.is_error:
                        return json.dumps({
                            "success": False,
                            "error": result.error_message
                        }, ensure_ascii=False)
                    else:
                        return json.dumps({
                            "success": True,
                            "content": result.content
                        }, ensure_ascii=False)

                # 在新的事件循环中调用工具
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    result = loop.run_until_complete(call_tool())
                    logger.info(f"MCP工具调用成功: {server_name}.{tool_name}")
                    return result
                finally:
                    loop.close()

        except Exception as e:
            logger.error(f"MCP工具调用失败: {e}")
            return json.dumps({
                "success": False,
                "error": f"MCP工具调用异常: {str(e)}"
            }, ensure_ascii=False)

    def initialize_mcp_tools(self) -> bool:
        """初始化MCP工具（同步接口）"""
        try:
            with self.get_session() as session:
                return session.initialized
        except Exception as e:
            logger.error(f"初始化MCP工具失败: {e}")
            return False

    def cleanup(self):
        """清理所有MCP会话"""
        with self._session_lock:
            if self._current_session:
                try:
                    asyncio.run(self._cleanup_session(self._current_session))
                except:
                    pass
                self._current_session = None

# 创建全局MCP同步包装器实例
mcp_sync_wrapper = MCPSyncWrapper()

# 便捷函数（同步接口）
def initialize_mcp_tools_sync() -> bool:
    """初始化MCP工具的同步函数"""
    return mcp_sync_wrapper.initialize_mcp_tools()

def call_mcp_tool_sync(server_name: str, tool_name: str, **kwargs) -> str:
    """调用MCP工具的同步函数"""
    return mcp_sync_wrapper.call_mcp_tool(server_name, tool_name, **kwargs)

def list_mcp_servers_sync() -> List[str]:
    """列出MCP服务器的同步函数"""
    return mcp_sync_wrapper.list_mcp_servers()

def list_mcp_tools_sync(server_name: str = None) -> Dict[str, List[str]]:
    """列出MCP工具的同步函数"""
    return mcp_sync_wrapper.list_mcp_tools(server_name)

def cleanup_mcp_sync():
    """清理MCP同步包装器"""
    mcp_sync_wrapper.cleanup()