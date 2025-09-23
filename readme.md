# AgentGo - 智能体系统 (MCP集成版)

AgentGo是一个基于Python的AI智能体系统，集成了MCP (Model Context Protocol) 功能，支持动态工具调用和智能浏览器交互。

## 🌟 核心特性

- **MCP集成**: 支持动态MCP工具发现和调用
- **智能浏览器交互**: 基于页面分析的智能XPath定位和交互
- **多工具支持**: 文件系统、浏览器自动化、视觉理解等
- **异步架构**: 高效的异步处理机制
- **可扩展**: 模块化设计，易于扩展新功能

## 📁 项目结构

```
AgentGoGit/
├── agent_go/              # 核心智能体模块
│   ├── agent_runner.py    # 智能体运行器
│   ├── chat_api.py        # AI模型接口
│   ├── tool.py            # 工具基类
│   ├── config/            # 配置文件
│   │   ├── browser_interaction_paradigm.py
│   │   └── search_strategy.py
│   └── tools/             # 工具集合
│       ├── mcp_tools.py       # MCP工具集成
│       ├── mcp_simple_sync.py # MCP同步调用
│       ├── filesystem.py      # 文件系统工具
│       ├── vision.py          # 视觉理解工具
│       └── system.py          # 系统工具
├── main.py               # 主程序入口
├── mcp_config.json       # MCP服务器配置
├── system_prompt.md      # 系统提示词
├── LICENSE               # 许可证
└── README.md             # 项目说明
```

## 🚀 快速开始

### 环境要求

- Python 3.8+
- 依赖包见requirements.txt (需要根据实际项目创建)

### 安装步骤

1. 克隆项目
```bash
git clone <repository-url>
cd AgentGoGit
```

2. 安装依赖
```bash
pip install -r requirements.txt
```

3. 配置MCP服务器
```bash
# 编辑 mcp_config.json 文件，配置所需的MCP服务器
```

4. 运行系统
```bash
python main.py
```

## 🔧 配置说明

### MCP服务器配置 (mcp_config.json)

系统支持多种MCP服务器：

- **browser-mcp**: 浏览器自动化服务器
- **filesystem-mcp**: 文件系统操作服务器
- **websearch-mcp**: 网络搜索服务器

### 系统提示词配置 (system_prompt.md)

包含智能体的角色定义、工具描述和交互范式，可根据需要自定义。

## 🎯 核心功能

### 智能浏览器交互范式

系统实现了"获取元素→分析结构→XPath定位→执行交互"的智能交互范式：

1. **获取页面元素**: 使用`browser-get-interactive-elements`
2. **分析页面结构**: 使用`browser-get-page-source`
3. **动态XPath生成**: 基于元素特征生成定位策略
4. **智能交互执行**: XPath点击 + JavaScript输入
5. **容错处理**: 多候选XPath策略

### MCP工具集成

- **动态工具发现**: 自动发现MCP服务器提供的工具
- **智能工具描述**: 生成详细的工具使用说明
- **异步调用支持**: 高效的异步工具调用机制

### 视觉理解

支持图片理解功能：
1. 浏览器截图保存
2. 图片路径设置给Vision工具
3. 智能体自动分析图片内容

### 基础能力
- **文件系统 (`filesystem.py`)**: 提供完整的文件操作能力
- **系统 (`system.py`)**: 提供获取当前时间、执行等待等基础系统功能
- **视觉 (`vision.py`)**: 赋予智能体"看"的能力

## 📖 使用示例

### 基本使用

```python
from agent_go.main import main

# 启动智能体
main()
```

### 智能浏览器交互

```python
# 智能体会自动按照以下范式进行网页交互：
# 1. 获取页面可交互元素
# 2. 分析页面结构
# 3. 生成XPath定位策略
# 4. 执行交互操作
# 5. 验证交互结果
```

## 🔍 技术特点

### 智能交互范式

- **无硬编码**: 不依赖预定义的XPath
- **动态分析**: 基于实际页面结构分析
- **容错处理**: 多种定位策略确保成功率
- **通用性强**: 适应不同网站结构

### MCP集成优势

- **工具发现**: 动态发现可用工具
- **描述生成**: 自动生成工具使用说明
- **异步调用**: 高效的工具执行机制
- **错误处理**: 完善的异常处理机制

## 📄 许可证

本项目采用MIT许可证，详见LICENSE文件。

## 🤝 贡献

欢迎提交Issue和Pull Request来改进项目。

## 📞 联系

如有问题，请通过GitHub Issues联系我们。
