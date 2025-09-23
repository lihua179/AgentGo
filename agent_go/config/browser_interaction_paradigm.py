#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能体浏览器交互通用范式
基于"分析-选择-操作"的通用交互模式
"""

# 通用浏览器交互范式
BROWSER_INTERACTION_PARADIGM = {
    "name": "动态元素发现与交互范式",
    "description": "先获取网页源码分析元素，再选择合适的XPath进行操作",
    "core_principles": [
        "1. Intelligent Analysis: Don't use hardcoded XPath, analyze page structure first",
        "2. Dynamic Selection: Choose optimal positioning strategy based on actual page elements",
        "3. Verification Confirmation: Verify element existence and interactivity before operation",
        "4. Flexible Response: Try multiple positioning strategies when failed"
    ],

    "interaction_flow": [
        {
            "步骤": 1,
            "阶段": "页面加载",
            "操作": "导航到目标URL并等待页面完全加载",
            "关键动作": [
                "使用browser-navigate导航",
                "等待5-8秒确保页面加载完成",
                "验证页面标题或关键元素确认加载成功"
            ]
        },
        {
            "步骤": 2,
            "阶段": "元素发现",
            "操作": "获取页面所有可交互元素",
            "关键动作": [
                "使用browser-get-interactive-elements获取所有可交互元素",
                "分析元素类型、属性和位置",
                "识别目标元素（搜索框、按钮等）"
            ]
        },
        {
            "步骤": 3,
            "阶段": "策略选择",
            "操作": "根据分析结果选择最佳交互策略",
            "关键动作": [
                "优先选择有明确ID的元素",
                "其次选择有唯一属性的元素",
                "最后考虑基于位置的定位",
                "准备备选策略"
            ]
        },
        {
            "步骤": 4,
            "阶段": "元素验证",
            "操作": "验证选定的元素是否存在且可交互",
            "关键动作": [
                "使用browser-get-element验证元素存在",
                "检查元素属性（type、name、class等）",
                "确认元素是否可见和可交互"
            ]
        },
        {
            "步骤": 5,
            "阶段": "执行交互",
            "操作": "按照选定的策略执行交互操作",
            "关键动作": [
                "输入框：XPath点击激活 + JavaScript输入",
                "按钮：直接点击或JavaScript触发",
                "链接：检查href属性后点击"
            ]
        },
        {
            "步骤": 6,
            "阶段": "结果验证",
            "操作": "验证交互操作是否成功",
            "关键动作": [
                "检查页面状态变化",
                "验证输入内容是否正确",
                "确认导航或操作结果"
            ]
        }
    ],

    "元素识别策略": {
        "搜索框": {
            "特征": [
                "type='search' 或 type='text'",
                "name包含 'q', 'query', 'search', 'keyword'",
                "id包含 'search', 'query', 'q', 'keyword'",
                "class包含 'search', 'input', 'textbox'",
                "placeholder包含 '搜索', 'search', '查找'"
            ],
            "定位优先级": [
                "有明确ID的元素",
                "有唯一name的元素",
                "有特定class的元素",
                "通过type和属性组合定位",
                "通过form层级关系定位"
            ]
        },
        "搜索按钮": {
            "特征": [
                "type='submit'",
                "type='button'",
                "text包含 '搜索', 'search', '查找', 'go'",
                "aria-label包含 '搜索'",
                "title包含 '搜索'"
            ],
            "定位优先级": [
                "表单内的submit按钮",
                "有明确ID的按钮",
                "有特定文本的按钮",
                "通过图标定位的按钮"
            ]
        },
        "链接": {
            "特征": [
                "标签为 <a>",
                "有href属性",
                "文本内容描述性较强"
            ],
            "定位策略": [
                "通过部分文本匹配",
                "通过href属性",
                "通过title属性",
                "通过DOM位置"
            ]
        }
    },

    "动态XPath生成规则": {
        "基础规则": [
            "//*[@id='{id}'] - 通过ID定位",
            "//{tag}[@name='{name}'] - 通过name属性定位",
            "//{tag}[@class='{class}'] - 通过class属性定位",
            "//{tag}[@type='{type}'] - 通过type属性定位",
            "//{tag}[contains(text(), '{text}')] - 通过文本内容定位",
            "//{tag}[@{attr}='{value}'] - 通过任意属性定位"
        ],
        "组合规则": [
            "//form[@id='{form_id}]//{tag}[@name='{name}'] - 通过form层级定位",
            "//div[@class='{container_class}']//{tag}[@type='{type}'] - 通过容器定位",
            "//*[@id='{container_id}']//*[contains(@class, '{partial_class}')] - 模糊class定位"
        ],
        "文本规则": [
            "//{tag}[normalize-space()='{text}'] - 精确文本匹配",
            "//{tag}[contains(normalize-space(), '{text}')] - 包含文本匹配",
            "//{tag}[starts-with(normalize-space(), '{text}')] - 起始文本匹配"
        ]
    },

    "智能分析策略": {
        "元素优先级评分": {
            "id存在": 10,
            "name唯一": 8,
            "class独特": 6,
            "type+属性组合": 5,
            "文本内容": 4,
            "位置关系": 3
        },
        "可靠性评估": {
            "高可靠性": ["唯一ID", "唯一name"],
            "中等可靠性": ["组合属性", "层级关系"],
            "低可靠性": ["纯文本", "位置定位"]
        }
    },

    "容错处理": {
        "元素未找到": [
            "尝试备选XPath",
            "使用更宽松的定位条件",
            "通过父元素查找",
            "使用文本搜索"
        ],
        "元素不可交互": [
            "使用JavaScript直接操作",
            "等待元素完全加载",
            "滚动到元素位置",
            "尝试模拟用户操作"
        ],
        "操作失败": [
            "等待重试",
            "使用备选操作方式",
            "检查页面状态",
            "重新加载页面"
        ]
    }
}

# 智能体提示模板
INTELLIGENT_BROWSER_PROMPT = """
## 智能浏览器交互范式

当你需要进行浏览器交互操作时，请遵循以下"分析-选择-操作"的通用范式：

### 🎯 核心原则
1. **智能分析**: 不要使用硬编码XPath，先分析页面结构
2. **动态选择**: 根据页面实际元素选择最佳定位策略
3. **验证确认**: 操作前验证元素存在性和可交互性
4. **灵活应对**: 失败时尝试多种定位策略

### 📋 交互流程

#### 第1步：页面加载与验证
```python
# 导航到目标URL
result = call_mcp_tool_simple('browser-mcp', 'browser-navigate', url='目标URL', timeout=10)
time.sleep(5)  # 等待页面完全加载

# 验证页面加载成功
title_js = "return document.title;"
title_result = call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript', script=title_js)
```

#### 第2步：元素发现与分析
```python
# 获取所有可交互元素
elements = call_mcp_tool_simple('browser-mcp', 'browser-get-interactive-elements')

# 分析元素特征，识别目标元素
for element in elements:
    if is_search_box(element):
        # 记录元素的XPath和属性
        candidate_xpaths.append(generate_xpath(element))
```

#### 第3步：策略选择与优化
```python
# 根据元素特征选择最佳定位策略
best_xpath = select_best_xpath(candidate_xpaths)
backup_xpaths = get_backup_strategies(best_xpath)
```

#### 第4步：元素验证
```python
# 验证选定的元素
element_result = call_mcp_tool_simple('browser-mcp', 'browser-get-element', xpath=best_xpath)
if "success" not in element_result:
    # 尝试备选策略
    for backup_xpath in backup_xpaths:
        element_result = call_mcp_tool_simple('browser-mcp', 'browser-get-element', xpath=backup_xpath)
        if "success" in element_result:
            best_xpath = backup_xpath
            break
```

#### 第5步：执行交互（搜索框示例）
```python
# 搜索框交互策略
call_mcp_tool_simple('browser-mcp', 'browser-click', xpath=best_xpath)
time.sleep(1)

# 使用JavaScript输入（避免interactable问题）
js_script = f'document.querySelector("input[type=\'search\']").value="搜索文本";'
call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript', script=js_script)
```

#### 第6步：结果验证
```python
# 验证输入结果
verify_js = "return document.querySelector('input[type=\'search\']").value;"
verify_result = call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript', script=verify_js)
```

### 🔍 元素识别特征

#### 搜索框特征
- `type='search'` 或 `type='text'`
- `name` 包含: q, query, search, keyword
- `id` 包含: search, query, q, keyword
- `placeholder` 包含: 搜索, search, 查找

#### 搜索按钮特征
- `type='submit'` 或 `type='button'`
- `text` 包含: 搜索, search, 查找, go
- `aria-label` 包含: 搜索

### 🛠️ 动态XPath生成

#### 基础规则
```python
# 通过ID定位
xpath = f"//*[@id='{element_id}']"

# 通过name定位
xpath = f"//input[@name='{element_name}']"

# 通过组合属性定位
xpath = f"//input[@type='{input_type}' and @name='{input_name}']"
```

#### 文本匹配
```python
# 精确文本匹配
xpath = f"//button[normalize-space()='{button_text}']"

# 包含文本匹配
xpath = f"//a[contains(normalize-space(), '{link_text}')]"
```

### ⚡ 容错处理

#### 元素未找到
1. 尝试更宽松的定位条件
2. 使用文本搜索替代XPath
3. 通过父元素查找子元素

#### 元素不可交互
1. 使用JavaScript直接操作
2. 等待元素完全加载
3. 滚动到元素位置

### 📝 操作示例

#### 智能搜索操作
```python
def intelligent_search(url, search_text):
    `Intelligent search operation`

    # 1. Page loading
    call_mcp_tool_simple('browser-mcp', 'browser-navigate', url=url)
    time.sleep(5)

    # 2. Discover search box
    elements = call_mcp_tool_simple('browser-mcp', 'browser-get-interactive-elements')
    search_box = find_search_box(elements)

    # 3. Execute search
    if search_box:
        xpath = search_box['xpath']
        call_mcp_tool_simple('browser-mcp', 'browser-click', xpath=xpath)
        time.sleep(1)

        # JavaScript input
        js_script = f"document.querySelector('input[type=\"search\"]').value='{search_text}';"
        call_mcp_tool_simple('browser-mcp', 'browser-execute-javascript', script=js_script)

        # Click search
        search_button = find_search_button(elements)
        if search_button:
            call_mcp_tool_simple('browser-mcp', 'browser-click', xpath=search_button['xpath'])
```

请记住这个通用范式，在所有浏览器交互任务中优先使用这种智能分析方法！
"""

def get_intelligent_browser_prompt():
    """获取智能浏览器交互提示"""
    return INTELLIGENT_BROWSER_PROMPT

def get_browser_paradigm_config():
    """获取浏览器交互范式配置"""
    return BROWSER_INTERACTION_PARADIGM

def generate_xpath_from_element(element):
    """根据元素特征生成XPath"""
    xpath_candidates = []

    # 基于ID
    if 'id' in element and element['id']:
        xpath_candidates.append(f"//*[@id='{element['id']}']")

    # 基于name
    if 'name' in element and element['name']:
        xpath_candidates.append(f"//{element.get('tag', '*')}[@name='{element['name']}']")

    # 基于type和name组合
    if 'type' in element and 'name' in element and element['type'] and element['name']:
        xpath_candidates.append(f"//{element.get('tag', '*')}[@type='{element['type']}' and @name='{element['name']}']")

    # 基于class
    if 'class' in element and element['class']:
        xpath_candidates.append(f"//{element.get('tag', '*')}[@class='{element['class']}']")

    # 基于文本内容
    if 'text' in element and element['text']:
        xpath_candidates.append(f"//{element.get('tag', '*')}[contains(text(), '{element['text']}')]")

    return xpath_candidates

def is_search_box(element):
    """判断元素是否为搜索框"""
    if element.get('tag') not in ['input', 'textarea']:
        return False

    # 检查type属性
    input_type = element.get('type', '').lower()
    if input_type in ['search', 'text']:
        return True

    # 检查name属性
    name = element.get('name', '').lower()
    search_indicators = ['q', 'query', 'search', 'keyword', 'find']
    if any(indicator in name for indicator in search_indicators):
        return True

    # 检查id属性
    element_id = element.get('id', '').lower()
    if any(indicator in element_id for indicator in search_indicators):
        return True

    # 检查placeholder
    placeholder = element.get('placeholder', '').lower()
    if any(indicator in placeholder for indicator in ['搜索', 'search', '查找']):
        return True

    return False

def is_search_button(element):
    """判断元素是否为搜索按钮"""
    tag = element.get('tag', '').lower()
    if tag not in ['input', 'button']:
        return False

    # 检查type属性
    input_type = element.get('type', '').lower()
    if input_type in ['submit', 'button']:
        return True

    # 检查文本内容
    text = element.get('text', '').lower()
    if any(keyword in text for keyword in ['搜索', 'search', '查找', 'go']):
        return True

    return False

def find_best_element(elements, element_type='search_box'):
    """在元素列表中找到最佳的目标元素"""
    candidates = []

    for element in elements:
        if element_type == 'search_box' and is_search_box(element):
            candidates.append(element)
        elif element_type == 'search_button' and is_search_button(element):
            candidates.append(element)

    if not candidates:
        return None

    # 评分系统：选择最佳候选
    def score_element(element):
        score = 0
        if element.get('id'):
            score += 10
        if element.get('name'):
            score += 8
        if element.get('type'):
            score += 5
        if element.get('class'):
            score += 3
        return score

    return max(candidates, key=score_element)

if __name__ == "__main__":
    # Test browser interaction paradigm
    print("Intelligent Browser Interaction Paradigm")
    print("=" * 50)

    config = get_browser_paradigm_config()
    print(f"Paradigm Name: {config['name']}")
    print(f"Description: {config['description']}")

    print("\nCore Principles:")
    for principle in config['core_principles']:
        print(f"  {principle}")

    print("\nInteraction Flow:")
    for step in config['interaction_flow']:
        print(f"  {step['step']}. {step['phase']}: {step['operation']}")

    print("\nTest Element Recognition:")
    test_elements = [
        {"tag": "input", "type": "search", "id": "search-box", "name": "q"},
        {"tag": "input", "type": "text", "name": "query", "class": "search-input"},
        {"tag": "button", "type": "submit", "text": "search"}
    ]

    for element in test_elements:
        print(f"  Element: {element}")
        print(f"    Is Search Box: {is_search_box(element)}")
        print(f"    Is Search Button: {is_search_button(element)}")
        xpath_candidates = generate_xpath_from_element(element)
        print(f"    Candidate XPath: {xpath_candidates}")
        print()