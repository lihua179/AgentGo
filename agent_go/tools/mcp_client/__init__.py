# -*- coding: utf-8 -*-
"""
MCP客户端模块
为AgentGo智能体提供MCP服务调用能力
"""

from .mcp_client import MCPClient, MCPManager, get_mcp_manager, initialize_mcp_servers

__all__ = ['MCPClient', 'MCPManager', 'get_mcp_manager', 'initialize_mcp_servers']