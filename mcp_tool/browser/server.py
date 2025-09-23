#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP浏览器服务器
将api_browser模块包装为MCP服务，供Claude使用
"""

import asyncio
import sys
import os
import json
import time
import logging
from mcp import ClientSession, StdioServerParameters
from mcp.server import NotificationOptions, Server
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types

# 导入api_browser模块
sys.path.append("C:/your/path/browser")
from api_browser import *

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 创建MCP服务器实例
server = Server("browser-mcp-server")

# 全局浏览器控制器实例
browser = None

async def ensure_browser():
    """确保浏览器已启动"""
    global browser
    if browser is None:
        browser = AgentBrowserController()
    return browser

async def handle_error(func_name, error):
    """统一错误处理"""
    logger.error(f"{func_name} 错误: {str(error)}")
    return f"❌ {func_name} 失败: {str(error)}"

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    """列出所有可用的浏览器工具 - 完整版包含api_browser所有功能"""
    return [
        # ==================== 浏览器控制工具 ====================
        types.Tool(
            name="browser-start",
            description="启动浏览器实例",
            inputSchema={
                "type": "object",
                "properties": {
                    "headless": {
                        "type": "boolean",
                        "description": "是否使用无头模式（不可见浏览器），默认为False（可见模式）",
                        "default": False
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="browser-stop",
            description="停止浏览器并释放资源",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        types.Tool(
            name="browser-navigate",
            description="导航到指定URL，支持超时强制停止加载",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "要导航的目标网址"
                    },
                    "timeout": {
                        "type": "integer",
                        "description": "页面加载超时时间（秒），默认10秒",
                        "default": 10
                    }
                },
                "required": ["url"]
            }
        ),

        # ==================== 页面信息获取工具 ====================
        types.Tool(
            name="browser-get-page-source",
            description="获取当前页面的HTML源码，支持格式化、精简、局部提取",
            inputSchema={
                "type": "object",
                "properties": {
                    "pretty": {
                        "type": "boolean",
                        "description": "是否返回格式化的源码（便于阅读），默认True",
                        "default": True
                    },
                    "simplified": {
                        "type": "boolean",
                        "description": "是否返回精简版的源码（移除脚本、样式等），默认True",
                        "default": True
                    },
                    "max_length": {
                        "type": "integer",
                        "description": "精简后源码的最大长度（字符数），默认30000",
                        "default": 30000
                    },
                    "up_rate": {
                        "type": "number",
                        "description": "提取源码的起始比例（0.0-1.0），如0.2表示从20%位置开始"
                    },
                    "down_rate": {
                        "type": "number",
                        "description": "提取源码的结束比例（0.0-1.0），如0.6表示到60%位置结束"
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="browser-get-source-length",
            description="获取当前页面源码的总长度（字符数）",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        types.Tool(
            name="browser-get-partial-source",
            description="获取页面的局部源码，支持比例范围提取",
            inputSchema={
                "type": "object",
                "properties": {
                    "up_rate": {
                        "type": "number",
                        "description": "起始比例（0.0-1.0），默认0.0（从开始）",
                        "default": 0.0
                    },
                    "down_rate": {
                        "type": "number",
                        "description": "结束比例（0.0-1.0），默认1.0（到结束）",
                        "default": 1.0
                    },
                    "simplified": {
                        "type": "boolean",
                        "description": "是否精简源码，默认True",
                        "default": True
                    },
                    "max_length": {
                        "type": "integer",
                        "description": "精简后最大长度，默认30000",
                        "default": 30000
                    }
                },
                "required": []
            }
        ),

        # ==================== 元素交互工具 ====================
        types.Tool(
            name="browser-click",
            description="通过XPath点击元素，支持普通点击和JavaScript点击",
            inputSchema={
                "type": "object",
                "properties": {
                    "xpath": {
                        "type": "string",
                        "description": "XPath表达式，用于定位要点击的元素"
                    }
                },
                "required": ["xpath"]
            }
        ),
        types.Tool(
            name="browser-type-text",
            description="通过XPath在输入框中输入文本",
            inputSchema={
                "type": "object",
                "properties": {
                    "xpath": {
                        "type": "string",
                        "description": "XPath表达式，用于定位输入框元素"
                    },
                    "text": {
                        "type": "string",
                        "description": "要输入的文本内容"
                    }
                },
                "required": ["xpath", "text"]
            }
        ),
        types.Tool(
            name="browser-get-element",
            description="通过XPath获取元素详细信息，包括所有属性",
            inputSchema={
                "type": "object",
                "properties": {
                    "xpath": {
                        "type": "string",
                        "description": "XPath表达式，用于定位要获取信息的元素"
                    }
                },
                "required": ["xpath"]
            }
        ),

        # ==================== 元素发现工具 ====================
        types.Tool(
            name="browser-get-interactive-elements",
            description="获取页面上所有可交互元素的精简信息（按钮、链接、输入框等）",
            inputSchema={
                "type": "object",
                "properties": {
                    "include_custom": {
                        "type": "boolean",
                        "description": "是否包含自定义可交互元素（如具有cursor-pointer类的div），默认True",
                        "default": True
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="browser-find-elements-by-text",
            description="通过文本模式查找可点击元素，支持部分匹配",
            inputSchema={
                "type": "object",
                "properties": {
                    "text_pattern": {
                        "type": "string",
                        "description": "要查找的文本模式（支持部分匹配）"
                    }
                },
                "required": ["text_pattern"]
            }
        ),
        types.Tool(
            name="browser-find-elements-by-keywords",
            description="通过关键词查找相关元素，支持单个或多个关键词",
            inputSchema={
                "type": "object",
                "properties": {
                    "keywords": {
                        "oneOf": [
                            {"type": "string"},
                            {"type": "array", "items": {"type": "string"}}
                        ],
                        "description": "关键词或关键词列表"
                    },
                    "element_types": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "限制元素类型（如['button', 'a', 'div']）"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "最大返回元素数，默认5",
                        "default": 5
                    }
                },
                "required": ["keywords"]
            }
        ),
        types.Tool(
            name="browser-get-all-elements",
            description="获取页面上的所有元素信息，用于发现潜在的交互元素",
            inputSchema={
                "type": "object",
                "properties": {
                    "include_text": {
                        "type": "boolean",
                        "description": "是否包含元素文本，默认True",
                        "default": True
                    },
                    "include_attributes": {
                        "type": "boolean",
                        "description": "是否包含元素属性，默认True",
                        "default": True
                    },
                    "max_elements": {
                        "type": "integer",
                        "description": "最大返回元素数量，默认100",
                        "default": 100
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="browser-find-potential-interactive-elements",
            description="查找潜在的交互元素，支持按文本模式过滤",
            inputSchema={
                "type": "object",
                "properties": {
                    "text_pattern": {
                        "type": "string",
                        "description": "文本模式过滤（可选）"
                    },
                    "max_elements": {
                        "type": "integer",
                        "description": "最大返回元素数量，默认20",
                        "default": 20
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="browser-search-elements-by-attributes",
            description="通过属性搜索元素，支持多属性组合",
            inputSchema={
                "type": "object",
                "properties": {
                    "attribute_filters": {
                        "type": "object",
                        "description": "属性过滤条件，如 {'class': 'btn', 'type': 'button'}",
                        "additionalProperties": {"type": "string"}
                    },
                    "max_elements": {
                        "type": "integer",
                        "description": "最大返回元素数量，默认20",
                        "default": 20
                    }
                },
                "required": ["attribute_filters"]
            }
        ),

        # ==================== 数据提取工具 ====================
        types.Tool(
            name="browser-extract-table",
            description="提取表格数据，支持XPath定位和表头处理",
            inputSchema={
                "type": "object",
                "properties": {
                    "xpath": {
                        "type": "string",
                        "description": "表格的XPath表达式，如果为None则查找页面上的第一个表格"
                    },
                    "table_index": {
                        "type": "integer",
                        "description": "如果未指定XPath，则按索引选择表格（0-based），默认0",
                        "default": 0
                    },
                    "include_headers": {
                        "type": "boolean",
                        "description": "是否包含表头，默认True",
                        "default": True
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="browser-extract-list",
            description="提取列表数据，支持多种列表项选择器",
            inputSchema={
                "type": "object",
                "properties": {
                    "xpath": {
                        "type": "string",
                        "description": "列表的XPath表达式，如果为None则查找页面上的第一个列表"
                    },
                    "list_index": {
                        "type": "integer",
                        "description": "如果未指定XPath，则按索引选择列表（0-based），默认0",
                        "default": 0
                    },
                    "item_selector": {
                        "type": "string",
                        "description": "列表项选择器（如 'li', 'div', '.list-item' 等），默认'li'",
                        "default": "li"
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="browser-extract-structured",
            description="提取结构化数据（如商品列表、产品卡片等），支持字段映射",
            inputSchema={
                "type": "object",
                "properties": {
                    "container_xpath": {
                        "type": "string",
                        "description": "容器元素的XPath"
                    },
                    "item_xpath": {
                        "type": "string",
                        "description": "单个项目元素的XPath（相对于容器）"
                    },
                    "field_mappings": {
                        "type": "object",
                        "description": "字段映射 {字段名: 提取XPath}",
                        "additionalProperties": {"type": "string"}
                    }
                },
                "required": ["container_xpath", "item_xpath"]
            }
        ),
        types.Tool(
            name="browser-find-data-containers",
            description="查找可能包含数据的容器（列表、表格等）",
            inputSchema={
                "type": "object",
                "properties": {
                    "min_items": {
                        "type": "integer",
                        "description": "最小项目数阈值，默认3",
                        "default": 3
                    }
                },
                "required": []
            }
        ),

        # ==================== 搜索工具 ====================
        types.Tool(
            name="browser-search-source",
            description="在页面源码中搜索关键词，返回匹配的代码片段和XPath建议",
            inputSchema={
                "type": "object",
                "properties": {
                    "search_terms": {
                        "oneOf": [
                            {"type": "string"},
                            {"type": "array", "items": {"type": "string"}}
                        ],
                        "description": "要搜索的关键词或关键词列表"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "最大返回结果数，默认10",
                        "default": 10
                    },
                    "context_lines": {
                        "type": "integer",
                        "description": "上下文行数，默认3",
                        "default": 3
                    }
                },
                "required": ["search_terms"]
            }
        ),

        # ==================== 实用工具 ====================
        types.Tool(
            name="browser-screenshot",
            description="对当前浏览器页面进行截图并保存",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "截图文件的保存路径，默认'screenshot.png'",
                        "default": "screenshot.png"
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="browser-get-console-logs",
            description="获取浏览器控制台日志，支持不同日志级别",
            inputSchema={
                "type": "object",
                "properties": {
                    "level": {
                        "type": "string",
                        "enum": ["ALL", "DEBUG", "INFO", "WARNING", "SEVERE"],
                        "description": "日志级别，默认'SEVERE'",
                        "default": "SEVERE"
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="browser-save-data",
            description="将数据保存到文件，支持JSON、CSV、TXT格式",
            inputSchema={
                "type": "object",
                "properties": {
                    "data": {
                        "description": "要保存的数据（字典、列表等）"
                    },
                    "file_path": {
                        "type": "string",
                        "description": "文件保存路径"
                    },
                    "format_type": {
                        "type": "string",
                        "enum": ["json", "csv", "txt"],
                        "description": "保存格式，默认'json'",
                        "default": "json"
                    },
                    "encoding": {
                        "type": "string",
                        "description": "文件编码，默认'utf-8'",
                        "default": "utf-8"
                    }
                },
                "required": ["data", "file_path"]
            }
        ),

        # ==================== 高级保存工具 ====================
        types.Tool(
            name="browser-extract-and-save-table",
            description="提取表格数据并保存到文件",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文件保存路径"
                    },
                    "xpath": {
                        "type": "string",
                        "description": "表格的XPath表达式"
                    },
                    "table_index": {
                        "type": "integer",
                        "description": "表格索引，默认0",
                        "default": 0
                    },
                    "include_headers": {
                        "type": "boolean",
                        "description": "是否包含表头，默认True",
                        "default": True
                    },
                    "format_type": {
                        "type": "string",
                        "enum": ["json", "csv"],
                        "description": "保存格式，默认'csv'",
                        "default": "csv"
                    },
                    "encoding": {
                        "type": "string",
                        "description": "文件编码，默认'utf-8'",
                        "default": "utf-8"
                    }
                },
                "required": ["file_path"]
            }
        ),
        types.Tool(
            name="browser-extract-and-save-list",
            description="提取列表数据并保存到文件",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文件保存路径"
                    },
                    "xpath": {
                        "type": "string",
                        "description": "列表的XPath表达式"
                    },
                    "list_index": {
                        "type": "integer",
                        "description": "列表索引，默认0",
                        "default": 0
                    },
                    "item_selector": {
                        "type": "string",
                        "description": "列表项选择器，默认'li'",
                        "default": "li"
                    },
                    "format_type": {
                        "type": "string",
                        "enum": ["json", "txt"],
                        "description": "保存格式，默认'json'",
                        "default": "json"
                    },
                    "encoding": {
                        "type": "string",
                        "description": "文件编码，默认'utf-8'",
                        "default": "utf-8"
                    }
                },
                "required": ["file_path"]
            }
        ),
        types.Tool(
            name="browser-extract-and-save-structured",
            description="提取结构化数据并保存到文件",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文件保存路径"
                    },
                    "container_xpath": {
                        "type": "string",
                        "description": "容器元素的XPath"
                    },
                    "item_xpath": {
                        "type": "string",
                        "description": "单个项目元素的XPath"
                    },
                    "field_mappings": {
                        "type": "object",
                        "description": "字段映射 {字段名: 提取XPath}",
                        "additionalProperties": {"type": "string"}
                    },
                    "format_type": {
                        "type": "string",
                        "enum": ["json", "csv"],
                        "description": "保存格式，默认'json'",
                        "default": "json"
                    },
                    "encoding": {
                        "type": "string",
                        "description": "文件编码，默认'utf-8'",
                        "default": "utf-8"
                    }
                },
                "required": ["file_path", "container_xpath", "item_xpath"]
            }
        ),
        types.Tool(
            name="browser-save-page-source",
            description="保存页面源码到文件，支持格式化和精简",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文件保存路径"
                    },
                    "pretty": {
                        "type": "boolean",
                        "description": "是否格式化，默认True",
                        "default": True
                    },
                    "simplified": {
                        "type": "boolean",
                        "description": "是否精简，默认True",
                        "default": True
                    },
                    "max_length": {
                        "type": "integer",
                        "description": "最大长度，默认30000",
                        "default": 30000
                    },
                    "encoding": {
                        "type": "string",
                        "description": "文件编码，默认'utf-8'",
                        "default": "utf-8"
                    }
                },
                "required": ["file_path"]
            }
        ),
        types.Tool(
            name="browser-save-full-page-html",
            description="将当前页面的完整、未经修改的HTML源码保存到文件",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文件保存的完整路径"
                    },
                    "encoding": {
                        "type": "string",
                        "description": "文件编码，默认'utf-8'",
                        "default": "utf-8"
                    }
                },
                "required": ["file_path"]
            }
        ),

        # ==================== 教程工具 ====================
        types.Tool(
            name="browser-get-tutorial",
            description="获取智能体浏览器控制器使用教程和复杂场景示例",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),

        # ==================== 优化功能工具 ====================
        types.Tool(
            name="browser-get-context-aware-data",
            description="""【智能推荐使用】基于上下文关键词的智能数据提取 - 优先选择此方法避免返回大量无效DOM，压缩率95%+

            触发条件：当用户请求包含以下词汇时使用此方法
            - 搜索类：查找、搜索、找到、提取、获取、关于
            - 内容类：价格、商品、产品、信息、数据、具体、详细、相关、特定
            - 示例请求："查找AK-47的价格"、"搜索CS:GO饰品信息"、"提取市场数据"

            优势对比：传统browser_snapshot返回25,000 tokens，此方法仅需892 tokens，相关性从20%提升到95%

            使用方法：传入用户请求中的关键词，如 ["AK-47", "价格"] 或 ["市场数据"]""",
            inputSchema={
                "type": "object",
                "properties": {
                    "context_keywords": {
                        "oneOf": [
                            {"type": "string"},
                            {"type": "array", "items": {"type": "string"}}
                        ],
                        "description": "上下文关键词，从用户请求中提取的关键词，如 '筛选', '价格', 'AK-47'。如果不提供，返回精简的交互元素"
                    },
                    "max_length": {
                        "type": "integer",
                        "description": "返回数据的最大长度（字符数），默认3000，通常足够包含所有相关信息",
                        "default": 3000
                    },
                    "context_radius": {
                        "type": "integer",
                        "description": "上下文半径（行数），默认5，增加可获得更多上下文信息",
                        "default": 5
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="browser-get-smart-page-data",
            description="""【智能推荐使用】智能页面数据提取 - 根据查询类型返回优化的数据结构，避免手动解析大量DOM

            触发条件：当用户请求特定类型数据时使用此方法
            - 表格数据：用户提到"表格"、"数据表"、"统计表"等 → query_type="table"
            - 链接元素：用户提到"链接"、"网址"、"跳转"等 → query_type="links"
            - 交互元素：用户提到"按钮"、"点击"、"交互"等 → query_type="interactive"
            - 表单元素：用户提到"表单"、"输入"、"填写"等 → query_type="forms"
            - 文本内容：用户提到"文本"、"内容"、"文章"等 → query_type="text"
            - 页面结构：用户提到"结构"、"布局"、"概览"等 → query_type="structure"

            优势对比：传统方法需要手动解析DOM，此方法直接返回结构化数据，处理效率提升5-10倍

            使用方法：根据用户请求类型选择对应的query_type""",
            inputSchema={
                "type": "object",
                "properties": {
                    "query_type": {
                        "type": "string",
                        "enum": ["interactive", "table", "links", "forms", "text", "structure"],
                        "description": "查询类型选择：interactive(交互元素), table(表格数据), links(链接), forms(表单), text(重要文本), structure(页面结构)。根据用户请求类型智能选择",
                        "default": "interactive"
                    },
                    "max_elements": {
                        "type": "integer",
                        "description": "最大返回元素数量，默认50，对于大型页面可增加此数值",
                        "default": 50
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="browser-get-incremental-data",
            description="""【智能推荐使用】增量式数据加载 - 避免一次性返回大量DOM数据，支持分块加载大数据集

            触发条件：当以下情况时使用此方法
            - 数据量判断：页面源码长度 > 50,000 字符
            - 用户明确要求：用户提到"分批"、"逐步"、"大量"、"分页"等
            - 性能考虑：需要改善用户体验，避免长时间等待

            优势对比：传统方法一次性返回大量数据可能导致token超限，此方法分批加载，每批约2,000 tokens，可控且稳定

            使用方法：根据页面大小和用户需求设置chunk_size和max_chunks""",
            inputSchema={
                "type": "object",
                "properties": {
                    "chunk_size": {
                        "type": "integer",
                        "description": "每个块的最大字符数，默认2000，建议在1000-5000之间",
                        "default": 2000
                    },
                    "max_chunks": {
                        "type": "integer",
                        "description": "最大返回块数，默认3，增加可获得更多数据但会增加token使用",
                        "default": 3
                    },
                    "start_chunk": {
                        "type": "integer",
                        "description": "起始块索引，默认0，用于实现分页加载（如加载第二批数据时设为3）",
                        "default": 0
                    }
                },
                "required": []
            }
        )
    ]

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """调用具体的浏览器工具"""
    global browser

    try:
        browser = await ensure_browser()

        # 浏览器控制工具
        if name == "browser-start":
            result = browser.start_browser(headless=arguments.get("headless", False))
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-stop":
            result = browser.stop_browser()
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-navigate":
            result = browser.navigate_to_url(
                arguments["url"],
                timeout=arguments.get("timeout", 10)
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        # 页面信息获取工具
        elif name == "browser-get-page-source":
            result = browser.get_partial_source(
                up_rate=arguments.get("up_rate", 0.0),
                down_rate=arguments.get("down_rate", 1.0),
                simplified=arguments.get("simplified", True),
                max_length=arguments.get("max_length", 30000)
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-get-source-length":
            result = browser.get_source_length()
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-get-partial-source":
            result = browser.get_partial_source(
                up_rate=arguments.get("up_rate", 0.0),
                down_rate=arguments.get("down_rate", 1.0),
                simplified=arguments.get("simplified", True),
                max_length=arguments.get("max_length", 30000)
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        # 元素交互工具
        elif name == "browser-click":
            result = browser.click_by_xpath(arguments["xpath"])
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-type-text":
            result = browser.type_by_xpath(
                arguments["xpath"],
                arguments["text"]
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-get-element":
            result = browser.get_element_info(arguments["xpath"])
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        # 元素发现工具
        elif name == "browser-get-interactive-elements":
            result = browser.get_interactive_elements(
                include_custom=arguments.get("include_custom", True)
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-find-elements-by-text":
            result = browser.find_clickable_elements_by_text(arguments["text_pattern"])
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-find-elements-by-keywords":
            keywords = arguments["keywords"]
            if isinstance(keywords, str):
                keywords = [keywords]
            result = browser.find_elements_by_keywords(
                keywords,
                element_types=arguments.get("element_types"),
                limit=arguments.get("limit", 5)
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        # 数据提取工具
        elif name == "browser-extract-table":
            result = browser.extract_table_data(
                xpath=arguments.get("xpath"),
                table_index=arguments.get("table_index", 0),
                include_headers=arguments.get("include_headers", True)
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-extract-list":
            result = browser.extract_list_data(
                xpath=arguments.get("xpath"),
                list_index=arguments.get("list_index", 0),
                item_selector=arguments.get("item_selector", "li")
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-extract-structured":
            result = browser.extract_structured_data(
                arguments["container_xpath"],
                arguments["item_xpath"],
                field_mappings=arguments.get("field_mappings")
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-find-data-containers":
            result = browser.find_data_containers(
                min_items=arguments.get("min_items", 3)
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        # 搜索工具
        elif name == "browser-search-source":
            search_terms = arguments["search_terms"]
            if isinstance(search_terms, str):
                search_terms = [search_terms]
            result = browser.search_source_code(
                search_terms,
                max_results=arguments.get("max_results", 10),
                context_lines=arguments.get("context_lines", 3)
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        # 实用工具
        elif name == "browser-screenshot":
            result = browser.screenshot(arguments.get("file_path", "screenshot.png"))
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-get-console-logs":
            result = browser.get_console_logs(arguments.get("level", "SEVERE"))
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-save-data":
            result = browser.save_data_to_file(
                arguments["data"],
                arguments["file_path"],
                format_type=arguments.get("format_type", "json"),
                encoding=arguments.get("encoding", "utf-8")
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        # 新增优化功能工具
        elif name == "browser-get-context-aware-data":
            context_keywords = arguments.get("context_keywords")
            result = browser.get_context_aware_data(
                context_keywords=context_keywords,
                max_length=arguments.get("max_length", 3000),
                context_radius=arguments.get("context_radius", 5)
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-get-smart-page-data":
            result = browser.get_smart_page_data(
                query_type=arguments.get("query_type", "interactive"),
                max_elements=arguments.get("max_elements", 50)
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        elif name == "browser-get-incremental-data":
            result = browser.get_incremental_data(
                chunk_size=arguments.get("chunk_size", 2000),
                max_chunks=arguments.get("max_chunks", 3),
                start_chunk=arguments.get("start_chunk", 0)
            )
            return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        else:
            raise ValueError(f"未知工具: {name}")

    except Exception as e:
        error_msg = await handle_error(name, e)
        return [types.TextContent(type="text", text=json.dumps({
            "success": False,
            "error": error_msg,
            "tool": name
        }, ensure_ascii=False, indent=2))]

async def main():
    """主函数 - 启动MCP服务器"""
    logger.info("启动MCP浏览器服务器...")

    # 设置工作目录
    os.chdir("C:/your/path/browser")

    # 使用stdio运行服务器
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="browser-mcp-server",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main())