# -*- coding: utf-8 -*-
"""
简化的MCP同步调用解决方案
直接使用异步运行，避免事件循环冲突
"""

import asyncio
import json
import logging
import os
import sys
from typing import Dict, Any, List, Optional

from .mcp_tools import mcp_tools

logger = logging.getLogger(__name__)

# 全局事件循环
_event_loop = None

def get_event_loop():
    """获取或创建事件循环"""
    global _event_loop
    if _event_loop is None or _event_loop.is_closed():
        _event_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_event_loop)
    return _event_loop

def run_async(coro):
    """在全局事件循环中运行异步函数"""
    loop = get_event_loop()
    try:
        if loop.is_running():
            # 如果事件循环正在运行，需要使用其他方法
            # 这里我们创建一个新的事件循环
            new_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(new_loop)
            try:
                return new_loop.run_until_complete(coro)
            finally:
                new_loop.close()
                asyncio.set_event_loop(loop)
        else:
            return loop.run_until_complete(coro)
    except Exception as e:
        logger.error(f"运行异步函数失败: {e}")
        # 最后的备用方案：创建独立的事件循环
        new_loop = asyncio.new_event_loop()
        try:
            return new_loop.run_until_complete(coro)
        finally:
            new_loop.close()

def initialize_mcp_tools_simple() -> bool:
    """初始化MCP工具（简化版）"""
    try:
        return run_async(mcp_tools.initialize())
    except Exception as e:
        logger.error(f"初始化MCP工具失败: {e}")
        return False

def list_mcp_servers_simple() -> List[str]:
    """列出MCP服务器（简化版）"""
    try:
        # 这是同步函数，不需要run_async
        return mcp_tools.list_mcp_servers()
    except Exception as e:
        logger.error(f"列出MCP服务器失败: {e}")
        return []

def list_mcp_tools_simple(server_name: str = None) -> Dict[str, List[str]]:
    """列出MCP工具（简化版）"""
    try:
        # 这也是同步函数，不需要run_async
        return mcp_tools.list_mcp_tools(server_name)
    except Exception as e:
        logger.error(f"列出MCP工具失败: {e}")
        return {}

def call_mcp_tool_simple(server_name: str, tool_name: str, **kwargs) -> str:
    """调用MCP工具（简化版）"""
    try:
        result = run_async(mcp_tools.call_mcp_tool(server_name, tool_name, **kwargs))
        return result
    except Exception as e:
        logger.error(f"MCP工具调用失败: {e}")
        return json.dumps({
            "success": False,
            "error": f"MCP工具调用异常: {str(e)}"
        }, ensure_ascii=False)

def cleanup_mcp_simple():
    """清理MCP资源"""
    global _event_loop
    try:
        if _event_loop and not _event_loop.is_closed():
            _event_loop.close()
        _event_loop = None
    except:
        pass