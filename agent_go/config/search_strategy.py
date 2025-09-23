#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
搜索框交互策略配置
针对百度等网站的搜索框交互问题，使用XPath+JavaScript方案
"""

# 搜索框交互策略配置
SEARCH_BOX_STRATEGY = {
    "name": "XPath点击+JavaScript输入",
    "description": "用于解决element not interactable问题的搜索框交互策略",
    "适用场景": [
        "百度搜索框",
        "其他可能出现element not interactable的搜索框",
        "需要绕过Selenium交互限制的输入框"
    ],
    "策略步骤": [
        {
            "步骤": 1,
            "操作": "XPath点击激活",
            "说明": "使用XPath定位并点击搜索框，确保元素获得焦点",
            "示例": "call_mcp_tool_simple('browser-mcp', 'browser-click', xpath='//*[@id=\"kw\"]')"
        },
        {
            "步骤": 2,
            "操作": "等待激活",
            "说明": "等待1-2秒确保元素完全激活",
            "示例": "time.sleep(1)"
        },
        {
            "步骤": 3,
            "操作": "JavaScript输入",
            "说明": "使用JavaScript直接设置搜索框的值，绕过interactable限制",
            "示例": "call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript', script='document.getElementById(\"kw\").value=\"搜索文本\";')"
        },
        {
            "步骤": 4,
            "操作": "验证输入",
            "说明": "验证搜索框是否成功获取了输入值",
            "示例": "call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript', script='return document.getElementById(\"kw\").value;')"
        },
        {
            "步骤": 5,
            "操作": "点击搜索按钮",
            "说明": "使用XPath定位并点击搜索按钮",
            "示例": "call_mcp_tool_simple('browser-mcp', 'browser-click', xpath='//*[@id=\"su\"]')"
        }
    ],
    "常见XPath模式": {
        "搜索框": [
            "//*[@id='kw']",
            "//input[@name='wd']",
            "//input[@class='s_ipt']",
            "//input[@type='text']"
        ],
        "搜索按钮": [
            "//*[@id='su']",
            "//input[@type='submit']",
            "//input[@value='百度一下']",
            "//button[@type='submit']"
        ]
    },
    # 必应搜索XPath模式
    "必应搜索": {
        "搜索框": [
            "//*[@id='sb_form_q']",
            "//input[@name='q']",
            "//input[@class='b_searchbox']",
            "//input[@type='search']",
            "//form[@id='sb_form']//input[@type='search']"
        ],
        "搜索按钮": [
            "//input[@id='search_icon']",
            "//button[@type='submit']",
            "//form[@id='sb_form']//button",
            "//*[@aria-label='搜索']"
        ],
        "JavaScript选择器": {
            "搜索框": "document.querySelector('input[type=\'search\']')",
            "搜索按钮": "document.querySelector('button[type=\'submit\']')"
        }
    },

    # 必应搜索XPath模式
    "必应搜索": {
        "搜索框": [
            "//*[@id='sb_form_q']",
            "//input[@name='q']",
            "//input[@class='b_searchbox']",
            "//input[@type='search']",
            "//form[@id='sb_form']//input[@type='search']"
        ],
        "搜索按钮": [
            "//input[@id='search_icon']",
            "//button[@type='submit']",
            "//form[@id='sb_form']//button",
            "//*[@aria-label='搜索']"
        ],
        "JavaScript选择器": {
            "搜索框": "document.querySelector('input[type=\'search\']')",
            "搜索按钮": "document.querySelector('button[type=\'submit\']')"
        }
    },

    "故障排除": {
        "element not interactable": "使用JavaScript直接设置值",
        "元素未找到": "检查XPath表达式是否正确",
        "点击无效": "增加等待时间或使用JavaScript触发点击事件",
        "输入失败": "确保先点击激活再使用JavaScript输入"
    },
    "代码模板": """
    # 搜索框交互策略示例代码
    def search_box_interaction(search_text, search_box_xpath="//*[@id='kw']", search_button_xpath="//*[@id='su']"):
        # 1. XPath点击激活搜索框
        call_mcp_tool_simple('browser-mcp', 'browser-click', xpath=search_box_xpath)
        time.sleep(1)

        # 2. JavaScript输入文本
        js_script = f'document.getElementById("kw").value="{search_text}";'
        call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript', script=js_script)

        # 3. 验证输入
        verify_result = call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript',
                                            script='return document.getElementById("kw").value;')
        print(f"搜索框内容: {verify_result}")

        # 4. 点击搜索按钮
        call_mcp_tool_simple('browser-mcp', 'browser-click', xpath=search_button_xpath)
        time.sleep(2)

        return verify_result
    """
}

# 智能体提示模板
AGENT_STRATEGY_PROMPT = """
当你需要进行搜索框交互操作时，特别是遇到"element not interactable"错误时，请使用以下策略：

## 搜索框交互策略

### 策略名称：XPath点击+JavaScript输入
这个策略专门用于解决搜索框等输入元素的交互问题。

### 操作步骤：
1. **XPath点击激活**：使用XPath定位并点击搜索框
2. **等待激活**：等待1-2秒确保元素获得焦点
3. **JavaScript输入**：使用JavaScript直接设置输入值
4. **验证输入**：检查输入是否成功
5. **点击搜索**：使用XPath点击搜索按钮

### 具体实现：
```python
# 1. 点击搜索框激活
call_mcp_tool_simple('browser-mcp', 'browser-click', xpath='//*[@id="kw"]')
time.sleep(1)

# 2. JavaScript输入搜索文本
search_text = "要搜索的内容"
js_script = f'document.getElementById("kw").value="{search_text}";'
call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript', script=js_script)

# 3. 验证输入
verify_result = call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript',
                                    script='return document.getElementById("kw").value;')

# 4. 点击搜索按钮
call_mcp_tool_simple('browser-mcp', 'browser-click', xpath='//*[@id="su"]')
```

### 适用场景：
- 百度搜索框交互
- 其他出现"element not interactable"错误的输入框
- 需要绕过Selenium限制的表单交互

请记住这个策略，在需要搜索框交互时优先使用。
"""

def get_search_strategy_prompt():
    """获取搜索框交互策略提示"""
    return AGENT_STRATEGY_PROMPT

def get_search_strategy_config():
    """获取搜索框交互策略配置"""
    return SEARCH_BOX_STRATEGY

def generate_interaction_code(search_text, search_box_xpath="//*[@id='kw']", search_button_xpath="//*[@id='su']"):
    """生成搜索框交互代码"""
    code_template = f'''
# 使用搜索框交互策略进行搜索
def search_with_strategy():
    """使用XPath+JavaScript策略进行搜索"""

    # 1. XPath点击激活搜索框
    print("点击搜索框...")
    call_mcp_tool_simple('browser-mcp', 'browser-click', xpath='{search_box_xpath}')
    time.sleep(1)

    # 2. JavaScript输入文本
    print("输入搜索文本...")
    js_script = f'document.getElementById("kw").value="{search_text}";'
    call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript', script=js_script)

    # 3. 验证输入
    print("验证输入...")
    verify_result = call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript',
                                        script='return document.getElementById("kw").value;')
    print(f"搜索框内容: {{verify_result}}")

    # 4. 点击搜索按钮
    print("点击搜索按钮...")
    call_mcp_tool_simple('browser-mcp', 'browser-click', xpath='{search_button_xpath}')
    time.sleep(2)

    return verify_result
'''
    return code_template

if __name__ == "__main__":
    # 测试策略配置
    print("搜索框交互策略配置")
    print("=" * 50)

    config = get_search_strategy_config()
    print(f"策略名称: {config['name']}")
    print(f"描述: {config['description']}")

    print("\n策略步骤:")
    for step in config['策略步骤']:
        print(f"  {step['步骤']}. {step['操作']}: {step['说明']}")

    print("\n代码模板:")
    print(generate_interaction_code("测试搜索"))