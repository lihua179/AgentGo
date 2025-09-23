# -*- coding: utf-8 -*-
"""
智能体浏览器控制器
专为AI智能体设计的浏览器自动化模块
提供页面源码获取和XPath交互功能
"""

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import json
import csv
import os


class AgentBrowserController:
    """智能体浏览器控制器"""

    def __init__(self):
        self.driver = None
        self.current_url = None

    def start_browser(self, headless=False):
        """
        启动浏览器

        参数:
            headless (bool): 是否使用无头模式，默认为False（可见模式）

        返回:
            bool: 启动成功返回True，失败返回False
        """
        try:
            if self.driver is not None:
                print("浏览器已经在运行")
                return True

            print("正在启动浏览器...")
            options = webdriver.ChromeOptions()
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--window-size=1200,800')
            # 启用日志记录
            options.set_capability('goog:loggingPrefs', {'browser': 'ALL'})

            if headless:
                options.add_argument('--headless')

            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
            print("[SUCCESS] 浏览器启动成功")
            return True

        except Exception as e:
            print(f"[ERROR] 浏览器启动失败: {e}")
            return False

    def stop_browser(self):
        """停止浏览器"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            self.current_url = None
            print("[SUCCESS] 浏览器已停止")
            return True
        else:
            print("[WARNING] 浏览器未运行")
            return False

    def navigate_to_url(self, url, timeout=10):
        fr"""
        导航到指定URL，支持超时强制停止加载

        参数:
            url (str): 要导航的URL
            timeout (int): 页面加载超时时间（秒），默认10秒

        返回:
            dict: 包含导航结果和页面基本信息
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            print(f"[NAV] 导航到: {url}")
            self.current_url = url

            # 设置页面加载超时
            self.driver.set_page_load_timeout(timeout)

            try:
                self.driver.get(url)
                print("[SUCCESS] 页面加载完成")
                load_status = "complete"
            except Exception as e:
                print(f"[TIMEOUT] 页面加载超时，强制停止: {e}")
                self.driver.execute_script("window.stop();")
                load_status = "timeout"

            # 获取页面基本信息
            page_info = {
                "success": True,
                "url": self.driver.current_url,
                "title": self.driver.title,
                "load_status": load_status,
                "timeout": timeout
            }

            return page_info

        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_page_source(self, pretty_format=True, simplified=False, max_length=50000,
                        up_rate=None, down_rate=None):
        """
        获取当前页面的HTML源码

        参数:
            pretty_format (bool): 是否返回格式化的源码（便于阅读）
            simplified (bool): 是否返回精简版的源码（移除脚本、样式等）
            max_length (int): 精简后源码的最大长度（字符数）
            up_rate (float): 提取源码的起始比例（0.0-1.0），如0.2表示从20%位置开始
            down_rate (float): 提取源码的结束比例（0.0-1.0），如0.6表示到60%位置结束

        返回:
            dict: 包含页面源码和元信息
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            # 等待页面基本加载完成
            WebDriverWait(self.driver, 5).until(
                lambda d: d.execute_script('return document.readyState') == 'complete'
            )

            # 获取页面源码
            page_source = self.driver.page_source
            original_length = len(page_source)

            # 提取局部源码（如果指定了比例）
            if up_rate is not None and down_rate is not None:
                start_pos = int(original_length * up_rate)
                end_pos = int(original_length * down_rate)
                page_source = page_source[start_pos:end_pos]
                print(f"📋 提取局部源码: {up_rate * 100}%-{down_rate * 100}% ({start_pos}-{end_pos} 字符)")

            # 如果需要精简源码
            if simplified:
                page_source = self._simplify_html(page_source, max_length)

            if pretty_format:
                # 简单的格式化
                import re
                formatted_source = re.sub(r'>', '>\n', page_source)
                formatted_source = re.sub(r'<(/?)(\w+)', r'\n<\1\2', formatted_source)
            else:
                formatted_source = page_source

            result = {
                "success": True,
                "source": formatted_source,
                "url": self.driver.current_url,
                "title": self.driver.title,
                "timestamp": time.time(),
                "simplified": simplified,
                "length": len(formatted_source),
                "original_length": original_length,
                "up_rate": up_rate,
                "down_rate": down_rate
            }

            print(f"[SUCCESS] 获取页面源码成功，长度: {len(formatted_source)} 字符 (原始长度: {original_length})")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_source_length(self):
        """
        获取当前页面源码的总长度（字符数）

        返回:
            dict: 包含源码长度信息
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            # 等待页面基本加载完成
            WebDriverWait(self.driver, 5).until(
                lambda d: d.execute_script('return document.readyState') == 'complete'
            )

            # 获取页面源码长度
            page_source = self.driver.page_source
            source_length = len(page_source)

            result = {
                "success": True,
                "length": source_length,
                "url": self.driver.current_url,
                "title": self.driver.title,
                "timestamp": time.time()
            }

            print(f"📏 页面源码总长度: {source_length} 字符")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_partial_source(self, up_rate=0.0, down_rate=1.0, simplified=True, max_length=30000):
        """
        获取页面的局部源码

        参数:
            up_rate (float): 起始比例（0.0-1.0），默认0.0（从开始）
            down_rate (float): 结束比例（0.0-1.0），默认1.0（到结束）
            simplified (bool): 是否精简源码
            max_length (int): 精简后最大长度

        返回:
            dict: 局部源码信息
        """
        return self.get_page_source(
            pretty_format=True,
            simplified=simplified,
            max_length=max_length,
            up_rate=up_rate,
            down_rate=down_rate
        )

    def _simplify_html(self, html_content, max_length=50000):
        """
        精简HTML内容，保留主要结构和交互元素

        参数:
            html_content (str): 原始HTML内容
            max_length (int): 最大长度限制

        返回:
            str: 精简后的HTML内容
        """
        import re

        # 移除脚本和样式内容
        simplified = re.sub(r'<script\b[^>]*>[\s\S]*?</script>', '', html_content)
        simplified = re.sub(r'<style\b[^>]*>[\s\S]*?</style>', '', simplified)

        # 移除注释
        simplified = re.sub(r'<!--[\s\S]*?-->', '', simplified)

        # 移除多余的空白字符
        simplified = re.sub(r'\s+', ' ', simplified)

        # 保留主要结构标签和交互元素
        # 只保留有意义的标签：div, span, a, button, input, form, select, textarea, img, ul, ol, li, table, etc.
        important_tags = ['div', 'span', 'a', 'button', 'input', 'form', 'select',
                          'textarea', 'img', 'ul', 'ol', 'li', 'table', 'tr', 'td',
                          'th', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'label']

        # 构建正则表达式匹配其他标签
        keep_pattern = '|'.join(important_tags)
        simplified = re.sub(rf'</?(?!({keep_pattern})\b)[^>]*>', '', simplified)

        # 截断到最大长度，但确保标签完整
        if len(simplified) > max_length:
            # 找到最后一个完整标签的结束位置
            last_tag_pos = simplified.rfind('>', 0, max_length)
            if last_tag_pos != -1:
                simplified = simplified[:last_tag_pos + 1]
            else:
                simplified = simplified[:max_length] + "..."

        return simplified

    def get_interactive_elements(self, include_custom_elements=False):
        """
        获取页面上所有可交互元素的精简信息

        参数:
            include_custom_elements (bool): 是否包含自定义可交互元素（如具有cursor-pointer类的div）

        返回:
            dict: 包含可交互元素信息
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            # 查找所有可交互元素
            interactive_elements = []

            # 1. 标准交互元素：按钮、链接、表单元素
            buttons = self.driver.find_elements(By.XPATH,
                                                "//button | //a | //input[@type='button'] | //input[@type='submit'] | //input[@type='reset']")
            for element in buttons:
                try:
                    interactive_elements.append({
                        "type": "button",
                        "text": element.text or element.get_attribute('value') or "",
                        "xpath": self._get_xpath(element),
                        "id": element.get_attribute('id') or "",
                        "classes": element.get_attribute('class') or "",
                        "tag": element.tag_name
                    })
                except:
                    continue

            # 2. 输入框和文本区域
            inputs = self.driver.find_elements(By.XPATH,
                                               "//input[@type='text'] | //input[@type='password'] | //input[@type='email'] | //input[@type='number'] | //input[@type='tel'] | //input[@type='url'] | //input[@type='search'] | //textarea")
            for element in inputs:
                try:
                    interactive_elements.append({
                        "type": "input",
                        "placeholder": element.get_attribute('placeholder') or "",
                        "xpath": self._get_xpath(element),
                        "id": element.get_attribute('id') or "",
                        "classes": element.get_attribute('class') or "",
                        "name": element.get_attribute('name') or "",
                        "tag": element.tag_name
                    })
                except:
                    continue

            # 3. 选择框
            selects = self.driver.find_elements(By.XPATH, "//select")
            for element in selects:
                try:
                    interactive_elements.append({
                        "type": "select",
                        "xpath": self._get_xpath(element),
                        "id": element.get_attribute('id') or "",
                        "classes": element.get_attribute('class') or "",
                        "name": element.get_attribute('name') or "",
                        "tag": element.tag_name
                    })
                except:
                    continue

            # 4. 复选框和单选按钮
            checkboxes = self.driver.find_elements(By.XPATH, "//input[@type='checkbox'] | //input[@type='radio']")
            for element in checkboxes:
                try:
                    interactive_elements.append({
                        "type": "checkbox" if element.get_attribute('type') == 'checkbox' else "radio",
                        "xpath": self._get_xpath(element),
                        "id": element.get_attribute('id') or "",
                        "classes": element.get_attribute('class') or "",
                        "name": element.get_attribute('name') or "",
                        "checked": element.is_selected(),
                        "tag": element.tag_name
                    })
                except:
                    continue

            # 5. 自定义可交互元素（如具有cursor-pointer类的div、span等）
            if include_custom_elements:
                custom_interactive = self.driver.find_elements(By.XPATH,
                                                               "//*[contains(@class, 'cursor-pointer') or contains(@class, 'clickable') or contains(@class, 'btn') or contains(@class, 'button') or @onclick or @onclick]")

                for element in custom_interactive:
                    try:
                        # 跳过已经是标准按钮的元素
                        if element.tag_name in ['button', 'a', 'input']:
                            continue

                        element_text = element.text.strip()
                        element_classes = element.get_attribute('class') or ""

                        # 只有包含文本或者有明显交互特征的才加入
                        if element_text or any(keyword in element_classes for keyword in
                                               ['cursor-pointer', 'clickable', 'btn', 'button']):
                            interactive_elements.append({
                                "type": "custom",
                                "text": element_text,
                                "xpath": self._get_xpath(element),
                                "id": element.get_attribute('id') or "",
                                "classes": element_classes,
                                "tag": element.tag_name,
                                "reason": "可点击元素（包含cursor-pointer类或交互特征）"
                            })
                    except:
                        continue

            # 6. 特殊处理：包含图标和文本的可交互容器（如您提到的筛选元素）
            icon_containers = self.driver.find_elements(By.XPATH,
                                                        "//*[(contains(@class, 'icon') or .//i[contains(@class, 'icon')]) and string-length(text()) > 0]")

            for element in icon_containers:
                try:
                    # 跳过已经包含的元素
                    if any(e['xpath'] == self._get_xpath(element) for e in interactive_elements):
                        continue

                    element_text = element.text.strip()
                    if element_text and len(element_text) > 0:
                        interactive_elements.append({
                            "type": "icon_container",
                            "text": element_text,
                            "xpath": self._get_xpath(element),
                            "id": element.get_attribute('id') or "",
                            "classes": element.get_attribute('class') or "",
                            "tag": element.tag_name,
                            "reason": "图标文本容器（可能可交互）"
                        })
                except:
                    continue

            # 去重：基于XPath
            unique_elements = []
            seen_xpaths = set()

            for elem in interactive_elements:
                if elem['xpath'] and elem['xpath'] not in seen_xpaths:
                    seen_xpaths.add(elem['xpath'])
                    unique_elements.append(elem)

            result = {
                "success": True,
                "elements": unique_elements,
                "count": len(unique_elements),
                "timestamp": time.time(),
                "include_custom": include_custom_elements
            }

            print(f"[SUCCESS] 获取到 {len(unique_elements)} 个可交互元素（包含自定义元素: {include_custom_elements}）")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def find_clickable_elements_by_text(self, text_pattern):
        """
        通过文本模式查找可点击元素

        参数:
            text_pattern (str): 要查找的文本模式（支持部分匹配）

        返回:
            dict: 匹配的元素列表
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            # 查找包含指定文本的元素
            elements = self.driver.find_elements(By.XPATH,
                                                 f"//*[contains(text(), '{text_pattern}') and (self::button or self::a or self::input or contains(@class, 'cursor-pointer') or contains(@class, 'clickable'))]")

            matched_elements = []
            for element in elements:
                try:
                    matched_elements.append({
                        "text": element.text,
                        "xpath": self._get_xpath(element),
                        "tag": element.tag_name,
                        "classes": element.get_attribute('class') or "",
                        "id": element.get_attribute('id') or ""
                    })
                except:
                    continue

            result = {
                "success": True,
                "elements": matched_elements,
                "count": len(matched_elements),
                "search_pattern": text_pattern
            }

            print(f"[SUCCESS] 找到 {len(matched_elements)} 个包含文本 '{text_pattern}' 的可点击元素")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def extract_table_data(self, xpath=None, table_index=0, include_headers=True):
        """
        提取表格数据

        参数:
            xpath (str): 表格的XPath表达式，如果为None则查找页面上的第一个表格
            table_index (int): 如果未指定XPath，则按索引选择表格（0-based）
            include_headers (bool): 是否包含表头

        返回:
            dict: 表格数据，包含表头和行数据
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            if xpath:
                table = self.driver.find_element(By.XPATH, xpath)
            else:
                tables = self.driver.find_elements(By.XPATH, "//table")
                if not tables or table_index >= len(tables):
                    return {"success": False, "error": f"未找到表格或索引 {table_index} 超出范围"}
                table = tables[table_index]

            # 提取表头
            headers = []
            if include_headers:
                header_rows = table.find_elements(By.XPATH, ".//thead//th | .//thead//td | .//tr[1]/th | .//tr[1]/td")
                headers = [header.text.strip() for header in header_rows if header.text.strip()]

            # 提取数据行
            rows = []
            data_rows = table.find_elements(By.XPATH, ".//tbody//tr | .//tr[position() > 1]")

            for row in data_rows:
                cells = row.find_elements(By.XPATH, ".//td")
                if cells:  # 只处理包含数据的行
                    row_data = [cell.text.strip() for cell in cells]
                    rows.append(row_data)

            # 如果没有找到表头，使用列索引作为表头
            if not headers and rows:
                headers = [f"列{i + 1}" for i in range(len(rows[0]))]

            result = {
                "success": True,
                "headers": headers,
                "rows": rows,
                "row_count": len(rows),
                "column_count": len(headers) if headers else (len(rows[0]) if rows else 0),
                "xpath": self._get_xpath(table) if xpath is None else xpath
            }

            print(f"[SUCCESS] 提取表格数据成功: {len(rows)} 行, {len(headers)} 列")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def extract_list_data(self, xpath=None, list_index=0, item_selector="li"):
        """
        提取列表数据

        参数:
            xpath (str): 列表的XPath表达式，如果为None则查找页面上的第一个列表
            list_index (int): 如果未指定XPath，则按索引选择列表（0-based）
            item_selector (str): 列表项选择器（如 "li", "div", ".list-item" 等）

        返回:
            dict: 列表数据，包含所有列表项
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            if xpath:
                list_element = self.driver.find_element(By.XPATH, xpath)
            else:
                lists = self.driver.find_elements(By.XPATH, f"//ul | //ol | //*[contains(@class, 'list')]")
                if not lists or list_index >= len(lists):
                    return {"success": False, "error": f"未找到列表或索引 {list_index} 超出范围"}
                list_element = lists[list_index]

            # 提取列表项
            items = list_element.find_elements(By.XPATH, f".//{item_selector} | .//*[contains(@class, 'item')]")
            item_data = [item.text.strip() for item in items if item.text.strip()]

            result = {
                "success": True,
                "items": item_data,
                "item_count": len(item_data),
                "xpath": self._get_xpath(list_element) if xpath is None else xpath,
                "item_selector": item_selector
            }

            print(f"[SUCCESS] 提取列表数据成功: {len(item_data)} 个列表项")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def extract_structured_data(self, container_xpath, item_xpath, field_mappings=None):
        """
        提取结构化数据（如商品列表、产品卡片等）

        参数:
            container_xpath (str): 容器元素的XPath
            item_xpath (str): 单个项目元素的XPath（相对于容器）
            field_mappings (dict): 字段映射 {字段名: 提取XPath}

        返回:
            dict: 结构化数据列表
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            container = self.driver.find_element(By.XPATH, container_xpath)
            items = container.find_elements(By.XPATH, item_xpath)

            structured_data = []

            for item in items:
                item_data = {}

                if field_mappings:
                    for field_name, field_xpath in field_mappings.items():
                        try:
                            field_element = item.find_element(By.XPATH, field_xpath)
                            item_data[field_name] = field_element.text.strip()
                        except:
                            item_data[field_name] = None
                else:
                    # 如果没有字段映射，提取所有文本内容
                    item_data["content"] = item.text.strip()

                structured_data.append(item_data)

            result = {
                "success": True,
                "data": structured_data,
                "item_count": len(structured_data),
                "container_xpath": container_xpath,
                "item_xpath": item_xpath
            }

            print(f"[SUCCESS] 提取结构化数据成功: {len(structured_data)} 个项目")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def find_data_containers(self, min_items=3):
        """
        查找可能包含数据的容器（列表、表格等）

        参数:
            min_items (int): 最小项目数阈值

        返回:
            dict: 找到的数据容器信息
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            containers = []

            # 查找表格
            tables = self.driver.find_elements(By.XPATH, "//table")
            for i, table in enumerate(tables):
                rows = table.find_elements(By.XPATH, ".//tr")
                if len(rows) >= min_items:
                    containers.append({
                        "type": "table",
                        "index": i,
                        "xpath": self._get_xpath(table),
                        "item_count": len(rows),
                        "description": f"表格 ({len(rows)} 行)"
                    })

            # 查找列表
            lists = self.driver.find_elements(By.XPATH, "//ul | //ol")
            for i, list_elem in enumerate(lists):
                items = list_elem.find_elements(By.XPATH, ".//li")
                if len(items) >= min_items:
                    containers.append({
                        "type": "list",
                        "index": i,
                        "xpath": self._get_xpath(list_elem),
                        "item_count": len(items),
                        "description": f"列表 ({len(items)} 项)"
                    })

            # 查找可能的数据容器（具有特定类名的div）
            data_containers = self.driver.find_elements(By.XPATH,
                                                        "//div[contains(@class, 'list') or contains(@class, 'grid') or contains(@class, 'container') or contains(@class, 'items')]")

            for i, container in enumerate(data_containers):
                # 估算项目数量（基于子元素）
                children = container.find_elements(By.XPATH, "./*")
                if len(children) >= min_items:
                    containers.append({
                        "type": "container",
                        "index": i,
                        "xpath": self._get_xpath(container),
                        "item_count": len(children),
                        "description": f"数据容器 ({len(children)} 个子元素)"
                    })

            result = {
                "success": True,
                "containers": containers,
                "total_containers": len(containers)
            }

            print(f"[SUCCESS] 找到 {len(containers)} 个数据容器")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def search_source_code(self, search_terms, max_results=10, context_lines=3):
        """
        在页面源码中搜索关键词，返回匹配的代码片段和XPath

        参数:
            search_terms (str/list): 要搜索的关键词或关键词列表
            max_results (int): 最大返回结果数
            context_lines (int): 上下文行数

        返回:
            dict: 包含匹配的代码片段和对应的XPath信息
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            # 获取页面源码
            source_result = self.get_page_source(pretty_format=True, simplified=False)
            if not source_result["success"]:
                return source_result

            source_code = source_result["source"]
            lines = source_code.split('\n')

            # 处理搜索词
            if isinstance(search_terms, str):
                search_terms = [search_terms]

            matches = []

            # 搜索匹配行
            for line_num, line in enumerate(lines):
                line_lower = line.lower()
                for term in search_terms:
                    if term.lower() in line_lower:
                        # 获取上下文
                        start_line = max(0, line_num - context_lines)
                        end_line = min(len(lines), line_num + context_lines + 1)
                        context = lines[start_line:end_line]

                        # 尝试提取XPath信息
                        xpath_info = self._extract_xpath_from_line(line, line_num, lines)

                        matches.append({
                            "line_number": line_num + 1,
                            "matched_line": line.strip(),
                            "context": context,
                            "search_term": term,
                            "xpath_info": xpath_info
                        })

                        if len(matches) >= max_results:
                            break

                if len(matches) >= max_results:
                    break

            result = {
                "success": True,
                "matches": matches,
                "total_matches": len(matches),
                "search_terms": search_terms,
                "max_results": max_results
            }

            print(f"[SUCCESS] 在源码中找到 {len(matches)} 个匹配项")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _extract_xpath_from_line(self, line, line_num, all_lines):
        """
        从代码行中提取XPath相关信息
        """
        try:
            # 简单的HTML标签提取
            import re

            # 提取标签名
            tag_match = re.search(r'<(\w+)', line)
            if not tag_match:
                return {"element_type": "unknown", "suggested_xpath": "//*[contains(text(), '...')]"}

            tag_name = tag_match.group(1)

            # 提取ID
            id_match = re.search(r'id=["\']([^"\']+)["\']', line)
            class_match = re.search(r'class=["\']([^"\']+)["\']', line)
            text_match = re.search(r'>([^<]+)<', line)

            xpath_suggestions = []

            # 基于ID的XPath
            if id_match:
                element_id = id_match.group(1)
                xpath_suggestions.append(f"//{tag_name}[@id='{element_id}']")

            # 基于class的XPath
            if class_match:
                class_name = class_match.group(1).split()[0]  # 取第一个class
                xpath_suggestions.append(f"//{tag_name}[contains(@class, '{class_name}')]")

            # 基于文本的XPath
            if text_match:
                text_content = text_match.group(1).strip()
                if text_content and len(text_content) < 50:  # 避免过长的文本
                    xpath_suggestions.append(f"//{tag_name}[contains(text(), '{text_content[:30]}')]")

            # 通用XPath
            xpath_suggestions.append(f"//{tag_name}")

            return {
                "element_type": tag_name,
                "has_id": bool(id_match),
                "has_class": bool(class_match),
                "has_text": bool(text_match),
                "suggested_xpaths": xpath_suggestions,
                "best_xpath": xpath_suggestions[0] if xpath_suggestions else f"//{tag_name}"
            }

        except Exception:
            return {"element_type": "unknown", "suggested_xpath": "//*[contains(text(), '...')]"}

    def find_elements_by_keywords(self, keywords, element_types=None, limit=5):
        """
        通过关键词查找相关元素

        参数:
            keywords (str/list): 关键词或关键词列表
            element_types (list): 限制元素类型（如['button', 'a', 'div']）
            limit (int): 最大返回元素数

        返回:
            dict: 匹配的元素信息
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            if isinstance(keywords, str):
                keywords = [keywords]

            if element_types is None:
                element_types = ['*']

            # 构建XPath查询
            xpath_parts = []
            for elem_type in element_types:
                if elem_type == '*':
                    elem_xpath = "//*"
                else:
                    elem_xpath = f"//{elem_type}"

                # 添加关键词条件
                keyword_conditions = " or ".join([f"contains(text(), '{keyword}')" for keyword in keywords])
                elem_xpath += f"[{keyword_conditions}]"
                xpath_parts.append(elem_xpath)

            full_xpath = " | ".join(xpath_parts)

            elements = self.driver.find_elements(By.XPATH, full_xpath)
            matched_elements = []

            for element in elements[:limit]:
                try:
                    element_info = {
                        "tag": element.tag_name,
                        "text": element.text.strip(),
                        "xpath": self._get_xpath(element),
                        "classes": element.get_attribute('class') or "",
                        "id": element.get_attribute('id') or ""
                    }
                    matched_elements.append(element_info)
                except:
                    continue

            result = {
                "success": True,
                "elements": matched_elements,
                "count": len(matched_elements),
                "keywords": keywords,
                "search_xpath": full_xpath
            }

            print(f"[SUCCESS] 通过关键词找到 {len(matched_elements)} 个元素")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_all_elements(self, include_text=True, include_attributes=True, max_elements=100):
        """
        获取页面上的所有元素信息，用于发现潜在的交互元素

        参数:
            include_text (bool): 是否包含元素文本
            include_attributes (bool): 是否包含元素属性
            max_elements (int): 最大返回元素数量

        返回:
            dict: 包含所有元素信息的字典
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            # 获取所有元素
            elements = self.driver.find_elements(By.XPATH, "//*")
            all_elements_info = []

            for i, element in enumerate(elements[:max_elements]):
                try:
                    element_info = {
                        "index": i,
                        "tag": element.tag_name,
                        "xpath": self._get_xpath(element),
                        "is_displayed": element.is_displayed(),
                        "is_enabled": element.is_enabled()
                    }

                    if include_text:
                        element_info["text"] = element.text.strip()

                    if include_attributes:
                        # 获取常用属性
                        attributes = {}
                        for attr in ['id', 'class', 'name', 'type', 'value', 'placeholder', 'href', 'title', 'alt']:
                            attr_value = element.get_attribute(attr)
                            if attr_value:
                                attributes[attr] = attr_value
                        element_info["attributes"] = attributes

                    # 判断是否为潜在交互元素
                    element_info["is_potential_interactive"] = self._is_potential_interactive(element)

                    all_elements_info.append(element_info)
                except Exception as e:
                    continue

            # 统计信息
            potential_interactive = [e for e in all_elements_info if e["is_potential_interactive"]]

            result = {
                "success": True,
                "elements": all_elements_info,
                "total_elements": len(all_elements_info),
                "potential_interactive_count": len(potential_interactive),
                "potential_interactive_elements": potential_interactive,
                "timestamp": time.time()
            }

            print(f"[SUCCESS] 获取到 {len(all_elements_info)} 个元素，其中 {len(potential_interactive)} 个为潜在交互元素")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _is_potential_interactive(self, element):
        """
        判断元素是否为潜在的交互元素
        """
        try:
            tag_name = element.tag_name.lower()

            # 标准交互元素
            if tag_name in ['a', 'button', 'input', 'select', 'textarea']:
                return True

            # 检查是否有交互相关的属性
            attributes_to_check = [
                'onclick', 'onchange', 'onmouseover', 'onmouseout',
                'onkeydown', 'onkeyup', 'onfocus', 'onblur'
            ]

            for attr in attributes_to_check:
                if element.get_attribute(attr):
                    return True

            # 检查类名中包含交互相关的关键词
            class_name = element.get_attribute('class') or ""
            interactive_keywords = [
                'btn', 'button', 'click', 'hover', 'active', 'focus',
                'cursor-pointer', 'cursor-hand', 'interactive', 'clickable',
                'dropdown', 'menu', 'tab', 'accordion', 'modal', 'dialog'
            ]

            if any(keyword in class_name.lower() for keyword in interactive_keywords):
                return True

            # 检查样式中的cursor属性
            style = element.get_attribute('style') or ""
            if 'cursor:' in style.lower() and any(cursor_type in style.lower()
                                                  for cursor_type in ['pointer', 'hand', 'grab']):
                return True

            # 检查是否有可见文本（可能表示可点击的文本元素）
            if element.text.strip() and len(element.text.strip()) < 50:
                return True

            return False

        except:
            return False

    def find_potential_interactive_elements(self, text_pattern=None, max_elements=20):
        """
        查找潜在的交互元素，支持按文本模式过滤

        参数:
            text_pattern (str): 文本模式过滤（可选）
            max_elements (int): 最大返回元素数量

        返回:
            dict: 包含潜在交互元素的信息
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            # 获取所有元素
            all_elements_result = self.get_all_elements(include_text=True, include_attributes=True,
                                                        max_elements=500)  # 获取更多元素用于筛选

            if not all_elements_result["success"]:
                return all_elements_result

            potential_elements = all_elements_result["potential_interactive_elements"]

            # 按文本模式过滤
            if text_pattern:
                filtered_elements = []
                for element in potential_elements:
                    element_text = element.get("text", "")
                    if text_pattern.lower() in element_text.lower():
                        filtered_elements.append(element)
                potential_elements = filtered_elements

            # 限制返回数量
            potential_elements = potential_elements[:max_elements]

            result = {
                "success": True,
                "elements": potential_elements,
                "count": len(potential_elements),
                "text_pattern": text_pattern,
                "timestamp": time.time()
            }

            print(f"[SUCCESS] 找到 {len(potential_elements)} 个潜在交互元素" +
                  (f"（包含文本 '{text_pattern}'）" if text_pattern else ""))
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def search_elements_by_attributes(self, attribute_filters, max_elements=20):
        """
        通过属性搜索元素

        参数:
            attribute_filters (dict): 属性过滤条件，如 {'class': 'btn', 'type': 'button'}
            max_elements (int): 最大返回元素数量

        返回:
            dict: 匹配的元素信息
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            # 构建XPath查询
            xpath_conditions = []
            for attr_name, attr_value in attribute_filters.items():
                if attr_name == 'class':
                    xpath_conditions.append(f"contains(@class, '{attr_value}')")
                else:
                    xpath_conditions.append(f"@{attr_name}='{attr_value}'")

            xpath_query = f"//*[{' and '.join(xpath_conditions)}]"

            elements = self.driver.find_elements(By.XPATH, xpath_query)
            matched_elements = []

            for element in elements[:max_elements]:
                try:
                    element_info = {
                        "tag": element.tag_name,
                        "text": element.text.strip(),
                        "xpath": self._get_xpath(element),
                        "classes": element.get_attribute('class') or "",
                        "id": element.get_attribute('id') or "",
                        "is_potential_interactive": self._is_potential_interactive(element)
                    }
                    matched_elements.append(element_info)
                except:
                    continue

            result = {
                "success": True,
                "elements": matched_elements,
                "count": len(matched_elements),
                "attribute_filters": attribute_filters,
                "search_xpath": xpath_query,
                "timestamp": time.time()
            }

            print(f"[SUCCESS] 通过属性搜索找到 {len(matched_elements)} 个元素")
            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_xpath(self, element):
        """
        生成元素的XPath（简化版）
        """
        try:
            return self.driver.execute_script("""
                function getElementXPath(element) {
                    if (element.id !== '')
                        return '//*[@id=\"' + element.id + '\"]';
                    if (element === document.body)
                        return '/html/body';

                    var ix = 0;
                    var siblings = element.parentNode.childNodes;
                    for (var i = 0; i < siblings.length; i++) {
                        var sibling = siblings[i];
                        if (sibling === element)
                            return getElementXPath(element.parentNode) + '/' + element.tagName.toLowerCase() + '[' + (ix + 1) + ']';
                        if (sibling.nodeType === 1 && sibling.tagName === element.tagName)
                            ix++;
                    }
                }
                return getElementXPath(arguments[0]);
            """, element)
        except:
            return ""

    def save_data_to_file(self, data, file_path, format_type="json", encoding="utf-8"):
        """
        将数据保存到指定文件

        参数:
            data: 要保存的数据（字典、列表等）
            file_path (str): 文件保存路径
            format_type (str): 保存格式，支持 "json", "csv", "txt"
            encoding (str): 文件编码，默认utf-8

        返回:
            dict: 保存操作结果
        """
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            if format_type == "json":
                with open(file_path, 'w', encoding=encoding) as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                print(f"[SUCCESS] JSON数据已保存到: {file_path}")

            elif format_type == "csv":
                if isinstance(data, dict) and "rows" in data and "headers" in data:
                    # 表格数据格式
                    with open(file_path, 'w', encoding=encoding, newline='') as f:
                        writer = csv.writer(f)
                        writer.writerow(data["headers"])
                        for row in data["rows"]:
                            writer.writerow(row)
                    print(f"[SUCCESS] CSV表格数据已保存到: {file_path}")

                elif isinstance(data, list) and all(isinstance(item, dict) for item in data):
                    # 结构化数据格式
                    if data:
                        fieldnames = data[0].keys()
                        with open(file_path, 'w', encoding=encoding, newline='') as f:
                            writer = csv.DictWriter(f, fieldnames=fieldnames)
                            writer.writeheader()
                            writer.writerows(data)
                        print(f"[SUCCESS] CSV结构化数据已保存到: {file_path}")
                    else:
                        print("[WARNING] 无数据可保存")
                        return {"success": False, "error": "无数据可保存"}

                else:
                    print("[WARNING] 不支持的CSV数据格式")
                    return {"success": False, "error": "不支持的CSV数据格式"}

            elif format_type == "txt":
                with open(file_path, 'w', encoding=encoding) as f:
                    if isinstance(data, dict):
                        for key, value in data.items():
                            f.write(f"{key}: {value}\n")
                    elif isinstance(data, list):
                        for item in data:
                            f.write(f"{item}\n")
                    else:
                        f.write(str(data))
                print(f"[SUCCESS] 文本数据已保存到: {file_path}")

            else:
                print(f"[WARNING] 不支持的格式类型: {format_type}")
                return {"success": False, "error": f"不支持的格式类型: {format_type}"}

            return {
                "success": True,
                "file_path": file_path,
                "format": format_type,
                "file_size": os.path.getsize(file_path) if os.path.exists(file_path) else 0
            }

        except Exception as e:
            error_msg = f"保存文件失败: {str(e)}"
            print(f"[ERROR] {error_msg}")
            return {"success": False, "error": error_msg}

    def extract_and_save_table_data(self, file_path, xpath=None, table_index=0,
                                    include_headers=True, format_type="csv", encoding="utf-8"):
        """
        提取表格数据并保存到文件

        参数:
            file_path (str): 文件保存路径
            xpath (str): 表格的XPath表达式
            table_index (int): 表格索引
            include_headers (bool): 是否包含表头
            format_type (str): 保存格式，"json" 或 "csv"
            encoding (str): 文件编码

        返回:
            dict: 包含提取和保存结果
        """
        # 提取表格数据
        table_result = self.extract_table_data(xpath, table_index, include_headers)
        if not table_result["success"]:
            return table_result

        # 保存数据
        save_result = self.save_data_to_file(table_result, file_path, format_type, encoding)

        result = {
            "success": save_result["success"],
            "extraction": table_result,
            "saving": save_result
        }

        if save_result["success"]:
            print(f"[SUCCESS] 表格数据已成功提取并保存到: {file_path}")
        else:
            print(f"[ERROR] 表格数据保存失败: {save_result.get('error', '未知错误')}")

        return result

    def extract_and_save_list_data(self, file_path, xpath=None, list_index=0,
                                   item_selector="li", format_type="json", encoding="utf-8"):
        """
        提取列表数据并保存到文件

        参数:
            file_path (str): 文件保存路径
            xpath (str): 列表的XPath表达式
            list_index (int): 列表索引
            item_selector (str): 列表项选择器
            format_type (str): 保存格式，"json" 或 "txt"
            encoding (str): 文件编码

        返回:
            dict: 包含提取和保存结果
        """
        # 提取列表数据
        list_result = self.extract_list_data(xpath, list_index, item_selector)
        if not list_result["success"]:
            return list_result

        # 保存数据
        save_result = self.save_data_to_file(list_result, file_path, format_type, encoding)

        result = {
            "success": save_result["success"],
            "extraction": list_result,
            "saving": save_result
        }

        if save_result["success"]:
            print(f"[SUCCESS] 列表数据已成功提取并保存到: {file_path}")
        else:
            print(f"[ERROR] 列表数据保存失败: {save_result.get('error', '未知错误')}")

        return result

    def extract_and_save_structured_data(self, file_path, container_xpath, item_xpath,
                                         field_mappings=None, format_type="json", encoding="utf-8"):
        """
        提取结构化数据并保存到文件

        参数:
            file_path (str): 文件保存路径
            container_xpath (str): 容器元素的XPath
            item_xpath (str): 单个项目元素的XPath
            field_mappings (dict): 字段映射
            format_type (str): 保存格式，"json" 或 "csv"
            encoding (str): 文件编码

        返回:
            dict: 包含提取和保存结果
        """
        # 提取结构化数据
        structured_result = self.extract_structured_data(container_xpath, item_xpath, field_mappings)
        if not structured_result["success"]:
            return structured_result

        # 保存数据
        save_data = structured_result.get("data", [])
        save_result = self.save_data_to_file(save_data, file_path, format_type, encoding)

        result = {
            "success": save_result["success"],
            "extraction": structured_result,
            "saving": save_result
        }

        if save_result["success"]:
            print(f"[SUCCESS] 结构化数据已成功提取并保存到: {file_path}")
        else:
            print(f"[ERROR] 结构化数据保存失败: {save_result.get('error', '未知错误')}")

        return result

    # ========== 新增优化功能 ==========

    def get_context_aware_data(self, context_keywords=None, max_length=3000, context_radius=5):
        """
        基于上下文关键词的智能数据提取 - 避免返回大量无效DOM

        参数:
            context_keywords (str/list): 上下文关键词，用于定位相关内容区域
            max_length (int): 返回数据的最大长度（字符数）
            context_radius (int): 上下文半径（行数）

        返回:
            dict: 只包含与关键词相关的HTML片段和数据
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            if not context_keywords:
                # 如果没有关键词，返回精简的交互元素
                return self.get_interactive_elements(include_custom=True)

            # 统一处理关键词格式
            if isinstance(context_keywords, str):
                context_keywords = [context_keywords]

            print(f"[CONTEXT-AWARE] 搜索关键词: {context_keywords}")

            # 搜索包含关键词的源码位置
            search_results = self.search_source_code(context_keywords, max_results=30, context_lines=context_radius)

            if not search_results["success"]:
                return search_results

            # 提取相关HTML片段
            relevant_html = []
            relevant_elements = []

            for match in search_results["matches"]:
                # 获取上下文HTML
                context_lines = match["context"]
                html_section = "\n".join(context_lines)

                # 计算相关性评分
                relevance_score = self._calculate_relevance_score(html_section, context_keywords)

                # 安全地获取XPath建议
                xpath_suggestion = "//*[contains(text(), '...')]"  # 默认值
                try:
                    if "xpath_info" in match and "best_xpath" in match["xpath_info"]:
                        xpath_suggestion = match["xpath_info"]["best_xpath"]
                except:
                    pass

                relevant_html.append({
                    "line_number": match["line_number"],
                    "html_content": html_section,
                    "relevance_score": relevance_score,
                    "matched_keywords": match["search_term"],
                    "xpath_suggestion": xpath_suggestion
                })

            # 按相关性排序
            relevant_html.sort(key=lambda x: x["relevance_score"], reverse=True)

            # 限制总长度
            total_length = 0
            filtered_html = []

            for section in relevant_html:
                section_length = len(section["html_content"])
                if total_length + section_length <= max_length:
                    filtered_html.append(section)
                    total_length += section_length
                else:
                    break

            # 查找相关的交互元素
            for section in filtered_html:
                xpath = section["xpath_suggestion"]
                if xpath and xpath != "//*[contains(text(), '...')]":
                    element_info = self._get_element_by_xpath_safe(xpath)
                    if element_info:
                        relevant_elements.append(element_info)

            result = {
                "success": True,
                "context_keywords": context_keywords,
                "relevant_html_sections": filtered_html,
                "relevant_elements": relevant_elements,
                "total_sections": len(filtered_html),
                "total_characters": total_length,
                "estimated_compression": f"{(total_length / 10000 * 100):.1f}% of typical page"
            }

            print(f"[SUCCESS] 上下文感知提取完成: {len(filtered_html)} 个相关片段, {total_length} 字符")
            return result

        except Exception as e:
            return {"success": False, "error": f"上下文感知提取失败: {str(e)}"}

    def get_smart_page_data(self, query_type="interactive", max_elements=50, **kwargs):
        """
        智能页面数据提取 - 根据查询类型返回不同的优化数据结构

        参数:
            query_type (str): 查询类型，支持:
                - "interactive": 交互元素
                - "table": 表格数据
                - "links": 链接元素
                - "forms": 表单元素
                - "text": 重要文本内容
                - "structure": 页面结构概览
            max_elements (int): 最大返回元素数量
            **kwargs: 额外参数

        返回:
            dict: 针对查询类型优化的数据结构
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            query_handlers = {
                "interactive": self._handle_interactive_query,
                "table": self._handle_table_query,
                "links": self._handle_links_query,
                "forms": self._handle_forms_query,
                "text": self._handle_text_query,
                "structure": self._handle_structure_query
            }

            handler = query_handlers.get(query_type.lower())
            if handler:
                result = handler(max_elements, **kwargs)
                result["query_type"] = query_type
                return result
            else:
                return {"success": False, "error": f"不支持的查询类型: {query_type}"}

        except Exception as e:
            return {"success": False, "error": f"智能查询失败: {str(e)}"}

    def get_incremental_data(self, chunk_size=2000, max_chunks=3, start_chunk=0):
        """
        增量式数据加载 - 避免一次性返回大量DOM数据

        参数:
            chunk_size (int): 每个块的最大字符数
            max_chunks (int): 最大返回块数
            start_chunk (int): 起始块索引

        返回:
            dict: 分块的数据，支持增量加载
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            source_length_info = self.get_source_length()
            if not source_length_info["success"]:
                return source_length_info

            total_length = source_length_info["length"]
            chunks = []

            for i in range(start_chunk, start_chunk + max_chunks):
                start_rate = i * (1.0 / (start_chunk + max_chunks))
                end_rate = (i + 1) * (1.0 / (start_chunk + max_chunks))

                # 获取该片段的精简数据
                chunk_data = self.get_partial_source(
                    up_rate=start_rate,
                    down_rate=end_rate,
                    simplified=True,
                    max_length=chunk_size
                )

                if not chunk_data["success"]:
                    continue

                chunk_info = {
                    "chunk_id": i,
                    "start_rate": start_rate,
                    "end_rate": end_rate,
                    "data": chunk_data["source"],
                    "length": len(chunk_data["source"]),
                    "progress": f"{((i+1) / (start_chunk + max_chunks) * 100):.1f}%"
                }

                chunks.append(chunk_info)

                # 如果没有数据了，提前结束
                if not chunk_data.get("source"):
                    break

            total_characters = sum(chunk["length"] for chunk in chunks)

            result = {
                "success": True,
                "chunks": chunks,
                "total_chunks": len(chunks),
                "total_characters": total_characters,
                "estimated_total_length": total_length,
                "compression_ratio": f"{(total_characters / total_length * 100):.1f}%",
                "next_chunk": start_chunk + len(chunks) if len(chunks) == max_chunks else None
            }

            print(f"[SUCCESS] 增量数据加载: {len(chunks)} 个块, {total_characters} 字符")
            return result

        except Exception as e:
            return {"success": False, "error": f"增量数据加载失败: {str(e)}"}

    def _calculate_relevance_score(self, html_content, keywords):
        """
        计算HTML片段与关键词的相关性评分
        """
        score = 0.0
        content_lower = html_content.lower()

        for keyword in keywords:
            keyword_lower = keyword.lower()

            # 精确匹配权重更高
            if keyword_lower in content_lower:
                score += 2.0

            # 部分匹配
            for word in keyword_lower.split():
                if word in content_lower:
                    score += 0.5

        # 包含交互元素加分
        interactive_indicators = ['button', 'input', 'select', 'textarea', 'onclick', 'href=']
        for indicator in interactive_indicators:
            if indicator in content_lower:
                score += 0.3

        # 包含数据结构加分
        structure_indicators = ['table', 'list', 'grid', 'container', 'items']
        for indicator in structure_indicators:
            if indicator in content_lower:
                score += 0.2

        return min(score, 10.0)  # 限制最大分数

    def _get_element_by_xpath_safe(self, xpath):
        """
        安全地通过XPath获取元素信息
        """
        try:
            element_info = self.get_element_info(xpath)
            if element_info["success"]:
                return element_info
        except:
            pass
        return None

    def _handle_interactive_query(self, max_elements, **kwargs):
        """处理交互元素查询"""
        return self.get_interactive_elements(include_custom=True)

    def _handle_table_query(self, max_elements, **kwargs):
        """处理表格数据查询"""
        tables = self.find_data_containers(min_items=3)
        if tables["success"] and tables["containers"]:
            # 返回第一个表格的数据
            first_table = tables["containers"][0]
            return self.extract_table_data(first_table["xpath"])
        return {"success": True, "data": [], "message": "未找到表格数据"}

    def _handle_links_query(self, max_elements, **kwargs):
        """处理链接元素查询"""
        links = self.find_elements_by_keywords(["href"], element_types=["a"], limit=max_elements)
        return links

    def _handle_forms_query(self, max_elements, **kwargs):
        """处理表单元素查询"""
        form_elements = self.find_elements_by_keywords(
            ["input", "select", "textarea", "form"],
            element_types=["input", "select", "textarea", "form"],
            limit=max_elements
        )
        return form_elements

    def _handle_text_query(self, max_elements, **kwargs):
        """处理文本内容查询"""
        # 提取重要文本内容（标题、段落等）
        text_elements = self.find_elements_by_keywords(
            ["h1", "h2", "h3", "p", "span"],
            element_types=["h1", "h2", "h3", "p"],
            limit=max_elements
        )
        return text_elements

    def _handle_structure_query(self, max_elements, **kwargs):
        """处理页面结构查询"""
        containers = self.find_data_containers(min_items=1)
        return containers

    def save_page_source(self, file_path, pretty=True, simplified=True,
                         max_length=30000, encoding="utf-8"):
        """
        保存页面源码到文件

        参数:
            file_path (str): 文件保存路径
            pretty (bool): 是否格式化
            simplified (bool): 是否精简
            max_length (int): 最大长度
            encoding (str): 文件编码

        返回:
            dict: 保存操作结果
        """
        # 获取页面源码
        source_result = self.get_page_source(pretty, simplified, max_length)
        if not source_result["success"]:
            return source_result

        # 保存源码
        try:
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, 'w', encoding=encoding) as f:
                f.write(source_result["source"])

            result = {
                "success": True,
                "file_path": file_path,
                "file_size": os.path.getsize(file_path),
                "source_info": source_result
            }
            print(f"[SUCCESS] 页面源码已保存到: {file_path}")
            return result

        except Exception as e:
            error_msg = f"保存页面源码失败: {str(e)}"
            print(f"[ERROR] {error_msg}")
            return {"success": False, "error": error_msg}

    def save_full_page_html(self, file_path, encoding="utf-8"):
        """
        将当前页面的完整、未经修改的HTML源码保存到文件。
        如果文件或目录不存在，会自动创建。

        参数:
            file_path (str): 文件保存的完整路径。
            encoding (str): 文件编码，默认为 utf-8。

        返回:
            dict: 保存操作的结果。
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            # 获取未经简化的完整页面源码
            full_source = self.driver.page_source

            # 确保目录存在
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            # 写入文件
            with open(file_path, 'w', encoding=encoding) as f:
                f.write(full_source)

            result = {
                "success": True,
                "file_path": file_path,
                "file_size": os.path.getsize(file_path)
            }
            print(f"[SUCCESS] 完整页面HTML已成功保存到: {file_path}")
            return result

        except Exception as e:
            error_msg = f"保存完整页面HTML失败: {str(e)}"
            print(f"[ERROR] {error_msg}")
            return {"success": False, "error": error_msg}

    def click_by_xpath(self, xpath):
        """
        通过XPath点击元素

        参数:
            xpath (str): XPath表达式

        返回:
            dict: 点击操作结果
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            print(f"[CLICK] 尝试点击XPath: {xpath}")
            element = self.driver.find_element(By.XPATH, xpath)

            # 获取元素信息（供智能体参考）
            element_info = {
                "tag": element.tag_name,
                "text": element.text,
                "classes": element.get_attribute("class") or "",
                "id": element.get_attribute("id") or "",
                "type": element.get_attribute("type") or ""
            }

            # 尝试点击，如果失败则使用JavaScript点击
            try:
                element.click()
                click_method = "normal"
            except Exception as click_error:
                print(f"[WARNING] 普通点击失败，使用JavaScript点击: {click_error}")
                self.driver.execute_script("arguments[0].click();", element)
                click_method = "javascript"

            result = {
                "success": True,
                "message": "点击成功",
                "element": element_info,
                "click_method": click_method,
                "xpath": xpath
            }

            print(f"[SUCCESS] 点击成功，方法: {click_method}")
            return result

        except Exception as e:
            return {"success": False, "error": f"XPath点击失败: {str(e)}", "xpath": xpath}

    def type_by_xpath(self, xpath, text):
        """
        通过XPath在输入框中输入文本

        参数:
            xpath (str): XPath表达式
            text (str): 要输入的文本

        返回:
            dict: 输入操作结果
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            print(f"[KEYBOARD] 尝试在XPath输入文本: {xpath}")
            element = self.driver.find_element(By.XPATH, xpath)

            # 清空现有文本并输入新文本
            element.clear()
            element.send_keys(text)

            result = {
                "success": True,
                "message": "输入成功",
                "text": text,
                "xpath": xpath
            }

            print(f"[SUCCESS] 输入成功: '{text}'")
            return result

        except Exception as e:
            return {"success": False, "error": f"XPath输入失败: {str(e)}", "xpath": xpath}

    def get_element_info(self, xpath):
        """
        通过XPath获取元素详细信息

        参数:
            xpath (str): XPath表达式

        返回:
            dict: 元素详细信息
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            element = self.driver.find_element(By.XPATH, xpath)

            element_info = {
                "success": True,
                "tag": element.tag_name,
                "text": element.text,
                "classes": element.get_attribute("class") or "",
                "id": element.get_attribute("id") or "",
                "name": element.get_attribute("name") or "",
                "type": element.get_attribute("type") or "",
                "value": element.get_attribute("value") or "",
                "placeholder": element.get_attribute("placeholder") or "",
                "href": element.get_attribute("href") or "",
                "xpath": xpath
            }

            print(f"[SUCCESS] 获取元素信息成功: {element_info['tag']}")
            return element_info

        except Exception as e:
            return {"success": False, "error": f"获取元素信息失败: {str(e)}", "xpath": xpath}

    def screenshot(self, file_path=fr"data.png"):
        fr"""
        对当前浏览器页面进行截图并保存

        参数:
            file_path (str): 截图文件的保存路径,如：data.png

        返回:
            dict: 截图操作结果
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            # 确保目录存在
            # os.makedirs(os.path.dirname(file_path), exist_ok=True)
            self.driver.save_screenshot(file_path)
            print(f"[SUCCESS] 截图已保存到: {file_path}")
            return {"success": True, "file_path": file_path}
        except Exception as e:
            error_msg = f"截图失败: {str(e)}"
            print(f"[ERROR] {error_msg}")
            return {"success": False, "error": error_msg}

    def get_console_logs(self, level="ALL"):
        """
        获取浏览器控制台日志

        参数:
            level (str): 日志级别，可以是 "ALL", "DEBUG", "INFO", "WARNING", "SEVERE"

        返回:
            dict: 包含日志信息
        """
        if not self.driver:
            return {"success": False, "error": "浏览器未启动"}

        try:
            logs = self.driver.get_log('browser')
            if level != "ALL":
                logs = [log for log in logs if log['level'] == level.upper()]

            print(f"[SUCCESS] 获取到 {len(logs)} 条 {level} 级别的控制台日志")
            return {"success": True, "logs": logs, "count": len(logs)}
        except Exception as e:
            error_msg = f"获取控制台日志失败: {str(e)}"
            print(f"[ERROR] {error_msg}")
            return {"success": False, "error": error_msg}


# 创建全局实例
browser_controller = AgentBrowserController()


# 智能体友好接口函数
def start_browser(headless=False):
    fr"""
    启动浏览器实例

    参数:
        headless (bool): 是否使用无头模式（不可见浏览器），默认为False（可见模式）

    返回:
        bool: 启动成功返回True，失败返回False

    示例:
         start_browser()  # 启动可见浏览器
        True
         start_browser(headless=True)  # 启动无头浏览器
        True
    """
    return browser_controller.start_browser(headless)


def stop_browser():
    fr"""
    停止浏览器并释放资源

    返回:
        bool: 停止成功返回True，浏览器未运行返回False

    示例:
         stop_browser()
        True
    """
    return browser_controller.stop_browser()


def navigate(url, timeout=10):
    """
    导航到指定URL

    参数:
        url (str): 要导航的目标网址
        timeout (int): 页面加载超时时间（秒），默认10秒

    返回:
        dict: 包含导航结果和页面基本信息

    示例:
         navigate("https://www.example.com", timeout=5)
        {'success': True, 'url': 'https://www.example.com', 'title': 'Example', 'load_status': 'complete', 'timeout': 5}
    """
    return browser_controller.navigate_to_url(url, timeout)


def get_page_source(pretty=True, simplified=True, max_length=30000, up_rate=None, down_rate=None):
    """
    获取当前页面的HTML源码

    参数:
        pretty (bool): 是否返回格式化的源码（便于阅读），默认True
        simplified (bool): 是否返回精简版的源码（移除脚本、样式等），默认True
        max_length (int): 精简后源码的最大长度（字符数），默认30000
        up_rate (float): 提取源码的起始比例（0.0-1.0），如0.2表示从20%位置开始
        down_rate (float): 提取源码的结束比例（0.0-1.0），如0.6表示到60%位置结束

    返回:
        dict: 包含页面源码和元信息

    示例:
        # 获取完整格式化源码
         get_page_source(pretty=True, simplified=False)

        # 获取精简版源码（推荐给智能体）
         get_page_source(pretty=True, simplified=True, max_length=30000)

        # 获取局部源码（20%-60%区间）
         get_page_source(up_rate=0.2, down_rate=0.6)

        # 获取原始未格式化源码
         get_page_source(pretty=False)
    """
    return browser_controller.get_page_source(pretty, simplified, max_length, up_rate, down_rate)


def get_source_length():
    """
    获取当前页面源码的总长度（字符数）

    返回:
        dict: 包含源码长度信息

    示例:
         length_info = get_source_length()
         print(f"源码总长度: {length_info['length']} 字符")
    """
    return browser_controller.get_source_length()


def get_partial_source(up_rate=0.0, down_rate=1.0, simplified=True, max_length=30000):
    """
    获取页面的局部源码

    参数:
        up_rate (float): 起始比例（0.0-1.0），默认0.0（从开始）
        down_rate (float): 结束比例（0.0-1.0），默认1.0（到结束）
        simplified (bool): 是否精简源码
        max_length (int): 精简后最大长度

    返回:
        dict: 局部源码信息

    示例:
        # 获取前50%的源码
         partial = get_partial_source(down_rate=0.5)

        # 获取20%-80%区间的源码
         partial = get_partial_source(up_rate=0.2, down_rate=0.8)

        # 获取后半部分源码（50%-100%）
         partial = get_partial_source(up_rate=0.5)
    """
    return browser_controller.get_partial_source(up_rate, down_rate, simplified, max_length)


def get_interactive_elements(include_custom=True):
    """
    获取页面上所有可交互元素的精简信息列表

    参数:
        include_custom (bool): 是否包含自定义可交互元素（如具有cursor-pointer类的div）

    返回:
        dict: 包含可交互元素信息列表

    示例:
        # 获取所有交互元素（包含自定义元素）
         elements = get_interactive_elements(include_custom=True)

        # 只获取标准交互元素
         elements = get_interactive_elements(include_custom=False)

         print(f"找到 {elements['count']} 个交互元素")
         for elem in elements['elements'][:5]:
             print(f"{elem['type']}: {elem.get('text', '')}")
    """
    return browser_controller.get_interactive_elements(include_custom)


def find_clickable_elements_by_text(text_pattern):
    """
    通过文本模式查找可点击元素

    参数:
        text_pattern (str): 要查找的文本模式（支持部分匹配）

    返回:
        dict: 匹配的元素列表

    示例:
        # 查找包含"筛选"文本的可点击元素
         elements = find_clickable_elements_by_text("筛选")
         for elem in elements['elements']:
             print(f"找到元素: {elem['text']} - XPath: {elem['xpath']}")
    """
    return browser_controller.find_clickable_elements_by_text(text_pattern)


def extract_table_data(xpath=None, table_index=0, include_headers=True):
    """
    提取表格数据

    参数:
        xpath (str): 表格的XPath表达式，如果为None则查找页面上的第一个表格
        table_index (int): 如果未指定XPath，则按索引选择表格（0-based）
        include_headers (bool): 是否包含表头

    返回:
        dict: 表格数据，包含表头和行数据

    示例:
        # 提取第一个表格数据
         table_data = extract_table_data()

        # 提取特定表格
         table_data = extract_table_data("//table[@class='data-table']")

        # 提取表格但不包含表头
         table_data = extract_table_data(include_headers=False)
    """
    return browser_controller.extract_table_data(xpath, table_index, include_headers)


def extract_list_data(xpath=None, list_index=0, item_selector="li"):
    """
    提取列表数据

    参数:
        xpath (str): 列表的XPath表达式，如果为None则查找页面上的第一个列表
        list_index (int): 如果未指定XPath，则按索引选择列表（0-based）
        item_selector (str): 列表项选择器（如 "li", "div", ".list-item" 等）

    返回:
        dict: 列表数据，包含所有列表项

    示例:
        # 提取第一个列表数据
         list_data = extract_list_data()

        # 提取特定列表
         list_data = extract_list_data("//ul[@class='product-list']")

        # 提取使用div作为列表项的列表
         list_data = extract_list_data(item_selector="div.item")
    """
    return browser_controller.extract_list_data(xpath, list_index, item_selector)


def extract_structured_data(container_xpath, item_xpath, field_mappings=None):
    """
    提取结构化数据（如商品列表、产品卡片等）

    参数:
        container_xpath (str): 容器元素的XPath
        item_xpath (str): 单个项目元素的XPath（相对于容器）
        field_mappings (dict): 字段映射 {字段名: 提取XPath}

    返回:
        dict: 结构化数据列表

    示例:
        # 提取商品列表
         data = extract_structured_data(
             "//div[@class='product-grid']",
             ".//div[@class='product-card']",
             {
                 "name": ".//h3",
                 "price": ".//span[@class='price']",
                 "description": ".//p"
             }
         )
    """
    return browser_controller.extract_structured_data(container_xpath, item_xpath, field_mappings)


def find_data_containers(min_items=3):
    """
    查找可能包含数据的容器（列表、表格等）

    参数:
        min_items (int): 最小项目数阈值

    返回:
        dict: 找到的数据容器信息

    示例:
        # 查找包含至少5个项目的数据容器
         containers = find_data_containers(min_items=5)
         for container in containers['containers']:
             print(f"{container['type']}: {container['description']}")
    """
    return browser_controller.find_data_containers(min_items)


def search_source_code(search_terms, max_results=10, context_lines=3):
    """
    在页面源码中搜索关键词，返回匹配的代码片段和XPath建议

    参数:
        search_terms (str/list): 要搜索的关键词或关键词列表
        max_results (int): 最大返回结果数
        context_lines (int): 上下文行数

    返回:
        dict: 包含匹配的代码片段和对应的XPath信息

    示例:
        # 搜索包含"筛选"的源码
         results = search_source_code("筛选")
         for match in results['matches']:
             print(f"行号: {match['line_number']}")
             print(f"建议XPath: {match['xpath_info']['best_xpath']}")

        # 搜索多个关键词
         results = search_source_code(["登录", "注册"])

        # 限制结果数量
         results = search_source_code("商品", max_results=5)
    """
    return browser_controller.search_source_code(search_terms, max_results, context_lines)


def find_elements_by_keywords(keywords, element_types=None, limit=5):
    """
    通过关键词查找相关元素

    参数:
        keywords (str/list): 关键词或关键词列表：单个'xxx',或者多个['xxx','xxx','xxx',...]
        element_types (list): 限制元素类型（如['button', 'a', 'div']）
        limit (int): 最大返回元素数

    返回:
        dict: 匹配的元素信息

    示例:
        # 查找包含"搜索"文本的元素
         elements = find_elements_by_keywords("搜索")

        # 只查找按钮元素
         elements = find_elements_by_keywords("提交", element_types=['button'])

        # 查找多个关键词
         elements = find_elements_by_keywords(["用户名", "密码"])
    """
    return browser_controller.find_elements_by_keywords(keywords, element_types, limit)


def get_all_elements(include_text=True, include_attributes=True, max_elements=100):
    """
    获取页面上的所有元素信息，用于发现潜在的交互元素

    参数:
        include_text (bool): 是否包含元素文本，默认True
        include_attributes (bool): 是否包含元素属性，默认True
        max_elements (int): 最大返回元素数量，默认100

    返回:
        dict: 包含所有元素信息的字典

    示例:
        # 获取所有元素信息
         all_elements = get_all_elements()
         print(f"找到 {all_elements['total_elements']} 个元素")
         print(f"其中 {all_elements['potential_interactive_count']} 个为潜在交互元素")

        # 获取前50个元素（不包含属性）
         elements = get_all_elements(include_attributes=False, max_elements=50)
    """
    return browser_controller.get_all_elements(include_text, include_attributes, max_elements)


def find_potential_interactive_elements(text_pattern=None, max_elements=20):
    fr"""
    查找潜在的交互元素，支持按文本模式过滤

    参数:
        text_pattern (str): 文本模式过滤（可选）
        max_elements (int): 最大返回元素数量，默认20

    返回:
        dict: 包含潜在交互元素的信息

    示例:
        # 查找所有潜在交互元素
         potential_elements = find_potential_interactive_elements()

        # 查找包含"筛选"文本的潜在交互元素
         filtered_elements = find_potential_interactive_elements("筛选")

        # 查找前10个潜在交互元素
         elements = find_potential_interactive_elements(max_elements=10)
    """
    return browser_controller.find_potential_interactive_elements(text_pattern, max_elements)


def search_elements_by_attributes(attribute_filters, max_elements=20):
    fr"""
    通过属性搜索元素

    参数:
        attribute_filters (dict): 属性过滤条件，如 {'class': 'btn', 'type': 'button'}
        max_elements (int): 最大返回元素数量，默认20

    返回:
        dict: 匹配的元素信息

    示例:
        # 搜索具有特定class的元素
         elements = search_elements_by_attributes({'class': 'btn-primary'})

        # 搜索具有多个属性的元素
         elements = search_elements_by_attributes({
    'class': 'dropdown',
             'data-toggle': 'dropdown'
         })

        # 搜索输入框元素
         elements = search_elements_by_attributes({'type': 'text'})
    """
    return browser_controller.search_elements_by_attributes(attribute_filters, max_elements)


def click(xpath):
    fr"""
    通过XPath表达式点击页面元素

    参数:
        xpath (str): XPath表达式，用于定位要点击的元素

    返回:
        dict: 点击操作结果，包含元素信息和操作状态

    示例:
        # 点击包含特定文本的按钮
         click("//button[text()='登录']")

        # 点击具有特定class的元素
         click("//div[@class='submit-btn']")

        # 点击链接
         click("//a[@href='/home']")
    """
    return browser_controller.click_by_xpath(xpath)


def type_text(xpath, text):
    fr"""
    通过XPath表达式在输入框中输入文本

    参数:
        xpath (str): XPath表达式，用于定位输入框元素
        text (str): 要输入的文本内容

    返回:
        dict: 输入操作结果

    示例:
        # 在用户名输入框中输入文本
         type_text("//input[@id='username']", "testuser")

        # 在搜索框中输入关键词
         type_text("//input[@placeholder='搜索']", "关键词")

        # 在密码框中输入密码
         type_text("//input[@type='password']", "mypassword123")
    """
    return browser_controller.type_by_xpath(xpath, text)


def get_element(xpath):
    fr"""
    通过XPath表达式获取元素的详细信息

    参数:
        xpath (str): 通过XPath表达式获取元素的详细信息

    参数:
        xpath (str): XPath表达式，用于定位要获取信息的元素

    返回:
        dict: 元素详细信息，包括标签、文本、属性等

    示例:
        # 获取按钮元素信息
         button_info = get_element("//button[@id='submit']")
         print(button_info['text'])  # 按钮文本
         print(button_info['classes'])  # 类名

        # 获取输入框信息
         input_info = get_element("//input[@name='email']")
         print(input_info['placeholder'])  # 占位符文本
         print(input_info['type'])  # 输入框类型
    """
    return browser_controller.get_element_info(xpath)


def screenshot(file_path):
    fr"""
    对当前浏览器页面进行截图并保存

    参数:
        file_path (str): 截图文件的保存路径

    返回:
        dict: 截图操作结果
    """
    return browser_controller.screenshot(file_path)


def get_console_logs(level="SEVERE"):
    """
    获取浏览器控制台日志

    参数:
        level (str): 日志级别，可以是 "ALL", "DEBUG", "INFO", "WARNING", "SEVERE"

    返回:
        dict: 包含日志信息
    """
    return browser_controller.get_console_logs(level)


def save_data_to_file(data, file_path, format_type="json", encoding="utf-8"):
    fr"""
    将数据保存到指定文件

    参数:
        data: 要保存的数据（字典、列表等）
        file_path (str): 文件保存路径
        format_type (str): 保存格式，支持 "json", "csv", "txt"
        encoding (str): 文件编码，默认utf-8

    返回:
        dict: 保存操作结果

    示例:
        # 保存JSON数据
         data = {"name": "test", "value": 123}
         save_data_to_file(data, "data.json")

        # 保存CSV表格数据
         table_data = extract_table_data()
         save_data_to_file(table_data, "table.csv", "csv")

        # 保存文本数据
         save_data_to_file("Hello World", "output.txt", "txt")
    """
    return browser_controller.save_data_to_file(data, file_path, format_type, encoding)


def extract_and_save_table_data(file_path, xpath=None, table_index=0,
                                include_headers=True, format_type="csv", encoding="utf-8"):
    fr"""
    提取表格数据并保存到文件

    参数:
        file_path (str): 文件保存路径
        xpath (str): 表格的XPath表达式
        table_index (int): 表格索引
        include_headers (bool): 是否包含表头
        format_type (str): 保存格式，"json" 或 "csv"
        encoding (str): 文件编码

    返回:
        dict: 包含提取和保存结果

    示例:
        # 提取并保存第一个表格
         result = extract_and_save_table_data("table_data.csv")

        # 提取特定表格并保存为JSON
         result = extract_and_save_table_data("table.json", "//table[@class='data']", format_type="json")
    """
    return browser_controller.extract_and_save_table_data(
        file_path, xpath, table_index, include_headers, format_type, encoding
    )


def extract_and_save_list_data(file_path, xpath=None, list_index=0,
                               item_selector="li", format_type="json", encoding="utf-8"):
    fr"""
    提取列表数据并保存到文件

    参数:
        file_path (str): 文件保存路径
        xpath (str): 列表的XPath表达式
        list_index (int): 列表索引
        item_selector (str): 列表项选择器
        format_type (str): 保存格式，"json" 或 "txt"
        encoding (str): 文件编码

    返回:
        dict: 包含提取和保存结果

    示例:
        # 提取并保存第一个列表
         result = extract_and_save_list_data("list_data.json")

        # 提取特定列表并保存为文本
         result = extract_and_save_list_data("list.txt", "//ul[@class='items']", format_type="txt")
    """
    return browser_controller.extract_and_save_list_data(
        file_path, xpath, list_index, item_selector, format_type, encoding
    )


def extract_and_save_structured_data(file_path, container_xpath, item_xpath,
                                     field_mappings=None, format_type="json", encoding="utf-8"):
    fr"""
    提取结构化数据并保存到文件

    参数:
        file_path (str): 文件保存路径
        container_xpath (str): 容器元素的XPath
        item_xpath (str): 单个项目元素的XPath
        field_mappings (dict): 字段映射
        format_type (str): 保存格式，"json" 或 "csv"
        encoding (str): 文件编码

    返回:
        dict: 包含提取和保存结果

    示例:
        # 提取商品列表并保存
         result = extract_and_save_structured_data(
             "products.json",
             "//div[@class='product-grid']",
             ".//div[@class='product-card']",
             {"name": ".//h3", "price": ".//span[@class='price']"}
         )
    """
    return browser_controller.extract_and_save_structured_data(
        file_path, container_xpath, item_xpath, field_mappings, format_type, encoding
    )


def save_page_source(file_path, pretty=True, simplified=True,
                     max_length=30000, encoding="utf-8"):
    fr"""
    保存页面源码到文件

    参数:
        file_path (str): 文件保存路径
        pretty (bool): 是否格式化
        simplified (bool): 是否精简
        max_length (int): 最大长度
        encoding (str): 文件编码

    返回:
        dict: 保存操作结果

    示例:
        # 保存完整页面源码
         save_page_source("page_source.html", simplified=False)

        # 保存精简版源码
         save_page_source("simplified_source.html", simplified=True)
    """
    return browser_controller.save_page_source(
        file_path, pretty, simplified, max_length, encoding
    )


def save_full_page_html(file_path, encoding="utf-8"):
    fr"""
    将当前页面的完整、未经修改的HTML源码保存到文件。
    如果文件或目录不存在，会自动创建。

    参数:
        file_path (str): 文件保存的完整路径。
        encoding (str): 文件编码，默认为 utf-8。

    返回:
        dict: 保存操作的结果。

    示例:
        # 将当前页面完整保存到 'snapshots/page1.html'
         save_full_page_html("snapshots/page1.html")
    """
    return browser_controller.save_full_page_html(file_path, encoding)


# ========== 新增优化功能接口 ==========

def get_context_aware_data(context_keywords=None, max_length=3000, context_radius=5):
    """
    基于上下文关键词的智能数据提取 - 避免返回大量无效DOM

    参数:
        context_keywords (str/list): 上下文关键词，如 "筛选", "价格", "AK-47"
        max_length (int): 返回数据的最大长度（字符数）
        context_radius (int): 上下文半径（行数）

    返回:
        dict: 只包含与关键词相关的HTML片段和数据

    示例:
        # 提取与"筛选"相关的内容
        context_data = get_context_aware_data("筛选")

        # 提取与多个关键词相关的内容
        context_data = get_context_aware_data(["价格", "库存", "购买"])

        # 在SteamDT网站提取AK-47相关信息
        context_data = get_context_aware_data("AK-47", max_length=2000)
    """
    return browser_controller.get_context_aware_data(context_keywords, max_length, context_radius)


def get_smart_page_data(query_type="interactive", max_elements=50, **kwargs):
    """
    智能页面数据提取 - 根据查询类型返回不同的优化数据结构

    参数:
        query_type (str): 查询类型:
            - "interactive": 交互元素（默认）
            - "table": 表格数据
            - "links": 链接元素
            - "forms": 表单元素
            - "text": 重要文本内容
            - "structure": 页面结构概览
        max_elements (int): 最大返回元素数量

    返回:
        dict: 针对查询类型优化的数据结构

    示例:
        # 只获取交互元素
        interactive_data = get_smart_page_data("interactive")

        # 只获取表格数据
        table_data = get_smart_page_data("table")

        # 只获取链接
        links_data = get_smart_page_data("links", max_elements=20)
    """
    return browser_controller.get_smart_page_data(query_type, max_elements, **kwargs)


def get_incremental_data(chunk_size=2000, max_chunks=3, start_chunk=0):
    """
    增量式数据加载 - 避免一次性返回大量DOM数据

    参数:
        chunk_size (int): 每个块的最大字符数
        max_chunks (int): 最大返回块数
        start_chunk (int): 起始块索引

    返回:
        dict: 分块的数据，支持增量加载

    示例:
        # 获取前3个数据块
        chunks = get_incremental_data(chunk_size=1500, max_chunks=3)

        # 继续获取后续数据
        more_chunks = get_incremental_data(start_chunk=3)
    """
    return browser_controller.get_incremental_data(chunk_size, max_chunks, start_chunk)


def use_teach():
    fr"""
    智能体浏览器控制器使用教程

    函数1 start_browser: 启动浏览器实例，参数headless控制是否无头模式,
    使用场景: 开始任何浏览器操作前必须先启动浏览器

    函数2 stop_browser: 停止浏览器并释放资源,
    使用场景: 完成浏览器操作后清理资源

    函数3 navigate: 导航到指定URL，支持超时设置,
    使用场景: 访问目标网页

    函数4 get_page_source: 获取页面HTML源码，支持格式化、精简、局部提取,
    使用场景: 分析页面结构，提取关键信息

    函数5 get_source_length: 获取页面源码总长度,
    使用场景: 了解页面复杂度，决定提取策略

    函数6 get_partial_source: 获取页面局部源码,
    使用场景: 提取特定区间的源码，节省token

    函数7 get_interactive_elements: 获取可交互元素信息,
    使用场景: 发现页面上的按钮、链接、输入框等交互元素

    函数8 find_clickable_elements_by_text: 通过文本查找可点击元素,
    使用场景: 根据文本内容定位特定交互元素

    函数9 extract_table_data: 提取表格数据,
    使用场景: 获取页面表格内容

    函数10 extract_list_data: 提取列表数据,
    使用场景: 获取页面列表内容

    函数11 extract_structured_data: 提取结构化数据,
    使用场景: 获取商品列表、产品卡片等结构化信息

    函数12 find_data_containers: 查找数据容器,
    使用场景: 发现页面上的表格、列表等数据容器

    函数13 search_source_code: 搜索源码关键词,
    使用场景: 在页面源码中查找特定内容

    函数14 find_elements_by_keywords: 通过关键词查找元素,
    使用场景: 根据文本内容定位元素

    函数15 get_all_elements: 获取所有元素信息,
    使用场景: 全面分析页面元素结构

    函数16 find_potential_interactive_elements: 查找潜在交互元素,
    使用场景: 发现标准方法遗漏的交互元素

    函数17 search_elements_by_attributes: 通过属性搜索元素,
    使用场景: 根据class、type等属性精确查找元素

    函数18 click: 通过XPath点击元素,
    使用场景: 执行点击操作

    函数19 type_text: 通过XPath输入文本,
    使用场景: 在输入框中输入内容

    函数20 get_element: 获取元素详细信息,
    使用场景: 查看特定元素的属性和状态

    函数21 get_context_aware_data: 基于上下文关键词的智能数据提取,
    使用场景: 只提取与特定关键词相关的DOM内容，避免大量无效数据

    函数22 get_smart_page_data: 智能页面数据提取,
    使用场景: 根据查询类型返回优化的数据结构

    函数23 get_incremental_data: 增量式数据加载,
    使用场景: 分块加载大型页面数据，避免token爆炸

    新功能使用示例:

    示例1: 上下文感知提取（推荐用于大型网站）
     start_browser()
     navigate("https://steamdt.com/mkt")
     # 只提取与"AK-47"相关的内容
     ak_data = get_context_aware_data("AK-47", max_length=2000)
     # 结果只包含AK-47相关的HTML片段，压缩率高达95%+

    示例2: 智能查询（根据需求选择数据类型）
     start_browser()
     navigate("https://example-ecommerce.com")
     # 只获取表格数据（忽略其他内容）
     table_data = get_smart_page_data("table")
     # 只获取交互元素
     interactive_data = get_smart_page_data("interactive")

    示例3: 增量加载（处理超大页面）
     start_browser()
     navigate("https://large-data-website.com")
     # 分块加载数据
     chunk1 = get_incremental_data(chunk_size=1500, max_chunks=2)
     chunk2 = get_incremental_data(start_chunk=2, max_chunks=2)
     # 总token使用量远小于传统方法

    传统方法 vs 新功能对比:

    传统方法 - get_page_source():
     - 返回: 10,000+ tokens
     - 包含: 完整页面DOM（大部分无效）
     - 速度: 慢（需要处理大量数据）
     - 适用: 完整页面分析

    新功能 - get_context_aware_data("关键词"):
     - 返回: 200-800 tokens
     - 包含: 只与关键词相关的内容
     - 速度: 快（智能过滤）
     - 适用: 有明确目标的查询

    新功能 - get_smart_page_data("table"):
     - 返回: 300-1000 tokens
     - 包含: 优化过的表格数据
     - 速度: 最快（直接定位）
     - 适用: 特定数据类型提取

    新功能 - get_incremental_data():
     - 返回: 1500 tokens/块
     - 包含: 分块的精简数据
     - 速度: 中等（可控分块）
     - 适用: 大型页面处理

    复杂场景组合使用示例:

    示例4: 电商网站智能搜索和筛选
     start_browser(headless=True)
     navigate("https://www.example-mall.com")
     # 智能提取搜索框
     search_elements = get_context_aware_data("搜索", max_length=1000)
     # 执行搜索
     type_text("//input[@placeholder='搜索商品']", "笔记本电脑")
     click("//button[text()='搜索']")
     # 智能提取筛选选项
     filter_elements = get_context_aware_data("筛选")
     # 选择品牌筛选
     click("//span[contains(text(),'联想')]")
     # 智能提取商品表格
     products = get_smart_page_data("table")

    示例5: 数据驱动的市场分析
     start_browser()
     navigate("https://steamdt.com/mkt")
     # 上下文感知提取AK-47数据
     ak_data = get_context_aware_data("AK-47", max_length=2000)
     # 智能提取价格表格
     price_table = get_smart_page_data("table")
     # 增量加载更多数据（如果需要）
     if price_table.get("row_count", 0) < 10:
         more_data = get_incremental_data(start_chunk=1)

    示例6: 多步骤表单智能填写
     start_browser()
     navigate("https://www.example-form.com/registration")
     # 智能提取表单元素
     form_elements = get_smart_page_data("forms")
     # 填写个人信息
     type_text("//input[@name='username']", "testuser")
     type_text("//input[@name='email']", "test@example.com")
     # 智能提取提交按钮
     submit_button = get_context_aware_data("提交", max_length=500)
     click("//button[text()='提交']")

    示例7: 动态内容智能抓取
     start_browser(headless=True)
     navigate("https://www.example-news.com")
     articles = []
     page = 1
     while page <= 3:  # 智能抓取3页内容
         # 上下文感知提取文章列表
         page_articles = get_context_aware_data("文章", max_length=1500)
         # 增量加载更多内容
         if page_articles["total_characters"] < 1000:
             more_content = get_incremental_data(start_chunk=page)
         # 查找下一页按钮
         next_buttons = find_clickable_elements_by_text("下一页")
         if not next_buttons['elements']:
             break
         click(next_buttons['elements'][0]['xpath'])
         page += 1
         time.sleep(2)

    示例8: 复杂交互场景 - 智能登录后操作
     start_browser()
     navigate("https://www.example-portal.com/login")
     # 智能提取登录表单
     login_form = get_context_aware_data("登录", max_length=1000)
     # 登录操作
     type_text("//input[@name='username']", "admin")
     type_text("//input[@name='password']", "password123")
     click("//button[text()='登录']")
     # 登录后操作 - 导航到仪表板
     navigate("https://www.example-portal.com/dashboard")
     # 智能提取用户数据
     user_data = get_context_aware_data("用户", max_length=1500)
     # 智能提取管理设置
     admin_elements = get_context_aware_data("管理", max_length=1000)
     # 执行管理操作
     click("//a[contains(text(),'管理设置')]")
     # 智能提取设置表单
     settings_form = get_smart_page_data("forms")

    性能优化建议:

    1. 优先使用上下文感知提取 (get_context_aware_data)
       - 适用: 有明确目标的查询
       - 优势: 压缩率最高，速度最快
       - 推荐: 90%的场景

    2. 次选智能查询 (get_smart_page_data)
       - 适用: 需要特定数据类型
       - 优势: 直接定位，无需搜索
       - 推荐: 结构化数据提取

    3. 最后考虑增量加载 (get_incremental_data)
       - 适用: 超大型页面或完整分析
       - 优势: 可控的分块加载
       - 推荐: 大型页面处理

    4. 传统方法 (get_page_source)
       - 适用: 完整页面分析
       - 劣势: token使用量大
       - 建议: 仅在必要时使用

    :return: 使用教程字符串
    """
    return "智能体浏览器控制器使用教程已加载，可通过解析此函数的docstring获取详细使用说明和复杂场景示例"


