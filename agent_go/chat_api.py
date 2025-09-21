# -*- coding: utf-8 -*-
"""
@author: Zed
@file: chat_api.txt
@time: 2024/11/13 0:46
@describe: 提供与外部对话的回调函数接口
"""

import sys
# import logging # Added logging
from openai import OpenAI
import time  # Added missing time import (used later)
import json  # Added missing json import (used later)
import base64
from typing import List, Dict  # Added missing typing import

try:
    from tool import logger
except ImportError as e:
    from .tool import logger
import openai
import tiktoken
import math
from PIL import Image
import os


def calculate_image_tokens(image_path):
    """
    计算图像Token数量（基于通义千问VL模型规则）。
    :param image_path: 图像文件路径
    :return: 图像对应的Token数量
    """
    # 打开图像并获取原始尺寸
    image = Image.open(image_path)
    original_height = image.height
    original_width = image.width

    # 将尺寸调整为28的整数倍（模型对齐要求）
    adjusted_height = round(original_height / 28) * 28
    adjusted_width = round(original_width / 28) * 28

    # Token数量计算基准：每28 * 28像素区域对应1个Token
    min_pixels = 28 * 28 * 4  # 对应最小4个Token
    max_pixels = 1280 * 28 * 28  # 对应最大1280个Token

    # 检查像素总数是否超出范围，并进行缩放调整
    total_pixels = adjusted_height * adjusted_width
    if total_pixels > max_pixels:
        # 计算缩放因子，使像素总数不超过上限
        scale_factor = math.sqrt(max_pixels / (original_height * original_width))
        new_height = math.floor(original_height * scale_factor / 28) * 28
        new_width = math.floor(original_width * scale_factor / 28) * 28
        total_pixels = new_height * new_width
    elif total_pixels < min_pixels:
        # 计算缩放因子，使像素总数不低于下限
        scale_factor = math.sqrt(min_pixels / (original_height * original_width))
        new_height = math.ceil(original_height * scale_factor / 28) * 28
        new_width = math.ceil(original_width * scale_factor / 28) * 28
        total_pixels = new_height * new_width
    # 计算Token数量：总像素数 / (28 * 28)
    token_count = total_pixels // (28 * 28)
    return token_count

__all__ = [
    "ChatAPI",
    "CharPrinter"
]


# 其他代码...
class CharPrinter:
    def __init__(self, max_width=40):
        self.max_width = max_width
        self.buffer = []  # 缓存当前行的字符列表
        self.visible_length = 0  # 当前行可见字符长度

    def _is_ansi(self, char):
        """判断是否是ANSI控制符"""
        return '\x1b' <= char <= '\x1f' or (char == '\\' and len(self.buffer) > 0 and self.buffer[-1] == '\\')

    def add_char(self, char):
        """添加单个字符到输出缓冲区"""
        try:
            if char in ('\n', '\r'):
                self.flush()
                self.buffer.append(char)
                return
        except UnicodeEncodeError as e:
            print(e)
            return

        # 计算新增字符的可见长度
        add_len = 1 if not self._is_ansi(char) else 0
        new_visible = self.visible_length + add_len

        # 处理自动换行
        if new_visible > self.max_width:
            self.flush()

        self.buffer.append(char)
        self.visible_length = new_visible

    def flush(self):
        """强制刷新当前行"""
        if self.buffer:
            try:
                # Note: CharPrinter still writes directly to stdout for streaming effect.
                # Logging individual characters might be too verbose.
                # We will log errors and key events in ChatAPI instead.
                sys.stdout.write(''.join(self.buffer))
                sys.stdout.flush()
            except UnicodeEncodeError as e:
                # Log the error instead of just printing
                logger.warning(f"UnicodeEncodeError in CharPrinter.flush: {e}. Skipping problematic characters.")
                pass  # Continue execution
            self.buffer = []
            self.visible_length = 0

    def dynamic_single_callback(self, c):
        self.add_char(c)
        self.flush()


class ChatAPI:
    """
    ChatAPI v1.7: 实现了对话历史的持久化存储
    """

    def __init__(self, api_key: str, model: str, base_url: str, prompt: str,
                 timeout: float = 1200.0,
                 token_max: int = 128000,
                 reduction_strategy: str = 'middle',
                 reduction_batch_size: int = 2,
                 callback_content=None, callback_reason_content=None,
                 load_his: str = None, is_img_model: bool = True):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.is_img_model = is_img_model
        self.prompt_message = {"role": 'system', "content": prompt}
        self.req = [self.prompt_message]
        self.printer = CharPrinter(max_width=40)
        self.callback_content = callback_content
        self.callback_reason_content = callback_reason_content
        
        self.history_dir = "ai_his_talk"
        self.history_file = None
        os.makedirs(self.history_dir, exist_ok=True)

        self._initialize_history(load_his)

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout
        )
        self.token_max = token_max
        self.reduction_strategy = reduction_strategy
        self.reduction_batch_size = reduction_batch_size
        try:
            self.encoding = tiktoken.encoding_for_model(self.model)
        except KeyError:
            logger.warning(f"模型 {self.model} 在 tiktoken 中未找到。回退到 cl100k_base。")
            self.encoding = tiktoken.get_encoding("cl100k_base")
        logger.info(
            f"ChatAPI 初始化完成，模型: {self.model}, 上下文削减策略: '{self.reduction_strategy}'")

    def add_assistant_message(self, assistant_response: str):
        """Adds an assistant message to the request history."""
        logger.debug(f"Adding assistant message (len: {len(assistant_response)}): {assistant_response[:100]}...")
        if assistant_response is not None:  # Ensure content is not None
            self.req.append({'role': 'assistant', 'content': assistant_response})

    def add_user_message(self, message: str, image_path: str = None):
        """根据模型能力，有条件地将用户消息（和图像）添加到请求历史中。"""
        logger.debug(f"添加用户消息 (长度: {len(message)}): {message[:100]}...")
        
        content_list = [{"type": "text", "text": message.replace('\n', '')}]

        if image_path:
            if self.is_img_model:
                try:
                    with open(image_path, "rb") as image_file:
                        base64_image = base64.b64encode(image_file.read()).decode('utf-8')
                    
                    content_list.append({
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                    })
                    logger.info(f"成功编码并添加图像: {image_path}")
                except Exception as e:
                    logger.error(f"处理图像失败 {image_path}: {e}", exc_info=True)
                    content_list[0]['text'] += f"\n[系统错误: 加载图像失败 {image_path}]"
            else:
                logger.warning(f"当前模型 ({self.model}) 不支持图像输入。已忽略图像: {image_path}")
                content_list[0]['text'] += f"\n[系统提示: 当前模型不支持图像，图像已被忽略]"

        # 对于仅文本模型，content 应该是字符串，而不是列表
        final_content = content_list if self.is_img_model and any(c['type'] == 'image_url' for c in content_list) else content_list[0]['text']

        if message is not None:
            self.req.append({'role': 'user', 'content': final_content})

    def _count_tokens(self, messages: List[Dict[str, any]]) -> int:
        """
        使用 OpenAI cookbook 中的逻辑，更准确地计算消息列表中的总 token 数。
        此版本已更新，以处理包含图像的消息。
        """
        tokens_per_message = 3
        tokens_per_name = 1

        num_tokens = 0
        for message in messages:
            num_tokens += tokens_per_message
            for key, value in message.items():
                if key == "content":
                    if isinstance(value, list):  # 处理多部分内容（文本和图像）
                        for item in value:
                            if item.get("type") == "text":
                                num_tokens += len(self.encoding.encode(item.get("text", "")))
                    elif isinstance(value, str):
                        num_tokens += len(self.encoding.encode(value))
                elif value:
                    num_tokens += len(self.encoding.encode(str(value)))
                    if key == "name":
                        num_tokens += tokens_per_name

        num_tokens += 3  # 每个回复都以 <|start|>assistant<|message|> 开头
        return num_tokens

    def update_system_prompt(self, new_prompt_content: str):
        """
        Updates the system prompt content.
        """
        self.prompt_message['content'] = new_prompt_content
        # If the first message is a system prompt, update it directly.
        if self.req and self.req[0]['role'] == 'system':
            self.req[0]['content'] = new_prompt_content
        logger.info("System prompt has been updated.")

    def get_system_prompt(self) -> str:
        """
        Retrieves the current system prompt content.
        """
        return self.prompt_message.get("content", "")

    def _prepare_messages_for_api(self, messages_to_send: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Prepares messages for the API, applying an intelligent context window reduction strategy.
        """
        if not messages_to_send or messages_to_send[0]['role'] != 'system':
            messages_to_send.insert(0, self.prompt_message)
        else:
            messages_to_send[0] = self.prompt_message

        current_tokens = self._count_tokens(messages_to_send)
        logger.debug(f"Initial token count: {current_tokens}. Max tokens: {self.token_max}")

        if current_tokens <= self.token_max:
            return messages_to_send

        history = messages_to_send[1:-1]

        while current_tokens > self.token_max and len(messages_to_send) > 2:
            if self.reduction_strategy == 'middle':
                # Remove a batch of user/assistant pairs from the middle of the history
                if len(history) < self.reduction_batch_size * 2:
                    logger.warning("Not enough messages in history to perform middle reduction. Stopping.")
                    break

                middle_index = len(history) // 2
                # Ensure we start at a 'user' message
                if history[middle_index]['role'] != 'user':
                    middle_index = max(0, middle_index - 1)

                start_del_index = max(0, middle_index - self.reduction_batch_size + 1)

                # We need to translate history index back to the main messages_to_send index
                main_start_del_index = start_del_index + 1  # +1 for system prompt

                del messages_to_send[main_start_del_index: main_start_del_index + self.reduction_batch_size * 2]
                # logger.info(f"Removed {self.reduction_batch_size * 2} messages from the middle.")

            elif self.reduction_strategy == 'start':
                # Remove a batch from the beginning of the history (after system prompt)
                del messages_to_send[1: 1 + self.reduction_batch_size * 2]
                # logger.info(f"Removed {self.reduction_batch_size * 2} messages from the start.")

            else:
                logger.error(f"Unknown reduction strategy: '{self.reduction_strategy}'. Stopping reduction.")
                break

            history = messages_to_send[1:-1]
            current_tokens = self._count_tokens(messages_to_send)
            logger.debug(f"New token count after removal: {current_tokens}")

        logger.debug(f"Prepared {len(messages_to_send)} messages for API call with {current_tokens} tokens.")
        self.req=messages_to_send
        return messages_to_send

    def get_response(self, tool_descriptions: str = ""):
        """
        从 OpenAI 兼容的 API 获取响应。
        动态地将工具描述注入到系统提示中。
        """
        if '{{TOOL_DESCRIPTIONS}}' in self.prompt_message['content']:
            final_prompt = self.prompt_message['content'].replace('{{TOOL_DESCRIPTIONS}}', tool_descriptions)
            current_prompt_message = {"role": "system", "content": final_prompt}
        else:
            current_prompt_message = self.prompt_message

        messages_to_send = list(self.req)
        if not messages_to_send or messages_to_send[0]['role'] != 'system':
            messages_to_send.insert(0, current_prompt_message)
        else:
            messages_to_send[0] = current_prompt_message

        messages_to_send = self._prepare_messages_for_api(messages_to_send)

        # 计算并打印输入 token
        input_tokens = self._count_tokens(messages_to_send)
        logger.info(f"向 LLM 发送请求: model={self.model}, 输入 Tokens: {input_tokens}")
        logger.debug(f"发送到 API 的消息: {json.dumps(messages_to_send, indent=2, ensure_ascii=False)}")

        try:
            responses = self.client.chat.completions.create(
                model=self.model,
                messages=messages_to_send,
                stream=True
            )
            logger.info("API 请求成功，正在流式传输响应...")
        except Exception as api_error:
            logger.error(f"API 调用失败: {api_error}", exc_info=True)
            raise

        res_total = ''
        print("\nAI 响应: ", end="")
        stream_start_time = time.time()
        first_token_received = False

        for response in responses:
            reason = getattr(response.choices[0].delta, 'reasoning_content', None)
            if reason:
                self.reason_callback(reason)

            res = getattr(response.choices[0].delta, 'content', None)
            if res:
                res_total += res
                self.callback_stream_single(res)

                if not first_token_received:
                    first_token_time = time.time() - stream_start_time
                    logger.info(f"在 {first_token_time:.2f} 秒内收到第一个 token。")
                    first_token_received = True

        stream_duration = time.time() - stream_start_time
        
        # 计算并打印输出 token
        output_tokens = len(self.encoding.encode(res_total))
        logger.info(
            f"完成流式响应。总长度: {len(res_total)}, 输出 Tokens: {output_tokens}, 持续时间: {stream_duration:.2f} 秒。")
        print()
        return res_total

    def chat(self, user_message: str, tool_descriptions: str = "", image_path: str = None) -> str:
        """
        处理用户消息，获取 AI 响应，并更新和保存历史记录。
        """
        if not self.history_file:
            self._generate_history_filename(user_message)

        # 仅当模型支持且提供了图像时，才计算图像 token
        if image_path and self.is_img_model:
            print('log image_path:',image_path)
            try:
                image_tokens = calculate_image_tokens(image_path)
                logger.info(f"计算图像 token: {image_tokens} for image: {image_path}")
            except Exception as e:
                logger.error(f"计算图像 token 失败: {e}", exc_info=True)
                user_message += f"\n[系统错误: 无法计算图像 token: {image_path}]"
        elif image_path and not self.is_img_model:
            # 如果模型不支持图像，则不应将图像路径传递给 add_user_message
            image_path = None

        # current_tokens = self._count_tokens(self.req) + len(self.encoding.encode(user_message)) + image_tokens
        # if current_tokens > self.token_max:
        #     logger.warning(f"潜在的 token 超出（{current_tokens}/{self.token_max}）。在发送前将应用上下文缩减。")

        self.add_user_message(user_message, image_path=image_path)
        
        # assistant_response = ""
        try:
            assistant_response = self.get_response(tool_descriptions=tool_descriptions)
        except Exception as e:
            logger.error(f"从 API 获取响应时出错: {e}", exc_info=True)
            assistant_response = f"[系统错误] API 调用失败: {e}"

        self.add_assistant_message(assistant_response)
        self.save_history()
        return assistant_response

    def _initialize_history(self, topic: str):
        """根据用户提供的主题初始化或加载历史记录。"""
        if not topic:
            logger.info("未提供对话主题，将在第一次用户消息后自动生成文件名。")
            return

        # 假设用户提供的主题不包含扩展名
        filename = f"{topic}.json"
        filepath = os.path.join(self.history_dir, filename)

        if os.path.exists(filepath):
            self.load_history(filename)
        else:
            self.history_file = filepath
            logger.info(f"这是一个新的对话主题。历史将保存到: {self.history_file}")

    def _generate_history_filename(self, first_message: str):
        """如果用户未提供主题，则根据第一条消息生成默认文件名。"""
        import re
        # 移除非法字符并截断
        safe_title = re.sub(r'[\\/*?:"<>|]', "", first_message)[:5]
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        self.history_file = os.path.join(self.history_dir, f"{timestamp}_{safe_title}.json")
        logger.info(f"新的对话历史文件已创建: {self.history_file}")

    def save_history(self):
        """将当前对话历史保存到文件。"""
        if not self.history_file:
            logger.warning("历史文件名未设置，无法保存。")
            return

        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.req, f, ensure_ascii=False, indent=2)
            logger.debug(f"对话历史已成功保存到 {self.history_file}")
        except Exception as e:
            logger.error(f"保存对话历史失败: {e}", exc_info=True)

    def load_history(self, filename: str):
        """从文件加载对话历史。"""
        filepath = os.path.join(self.history_dir, filename)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                self.req = json.load(f)
            self.history_file = filepath
            if not self.req or self.req[0].get('role') != 'system':
                self.req.insert(0, self.prompt_message)
            else:
                self.prompt_message = self.req[0]
            logger.info(f"对话历史已从 {filepath} 加载")
        except FileNotFoundError:
            logger.warning(f"历史文件未找到: {filepath}。将创建一个新的历史。")
            self.history_file = filepath
        except Exception as e:
            logger.error(f"加载对话历史失败: {e}", exc_info=True)

    def callback_stream_single(self, res: str):
        """Callback for handling a single chunk of the response stream."""
        self.printer.dynamic_single_callback(res)
        if self.callback_content:
            try:
                self.callback_content(res)
            except Exception as e:
                logger.error(f"Error in content callback: {e}", exc_info=True)

    def reason_callback(self, reason: str):
        """Callback for handling reasoning content stream."""
        logger.debug(f"Received reasoning chunk: {reason[:100]}...")
        # Optionally print reasoning differently or log it
        try:
            print(f"{reason}", end="")
        except UnicodeEncodeError as e:
            print(f"[系统错误] 响应内容包含无法打印的字符: {e}")
        # Keep printing for visual feedback if desired
        # self.printer.dynamic_single_callback(f"\n[Reasoning]: {reason}")
        if self.callback_reason_content:
            try:
                self.callback_reason_content(reason)
            except Exception as e:
                logger.error(f"Error in reason callback: {e}", exc_info=True)


# Example usage (optional, consider removing or guarding better)
if __name__ == '__main__':
    logger.info("ChatAPI Module - Standalone Example Usage (requires valid API key)")
    try:
        import os  # Ensure os is imported for environ access

        prompt = ""

        chat_api = ChatAPI(api_key='sk-adfd6add67614d71afdb463fb124f545',
                           base_url="https://api.deepseek.com",  # Example: Use OpenAI directly
                           model='deepseek-reasoner',
                           prompt=prompt,
                           token_max=64000,
                           )
        while True:
            info = input("请输入对话：")
            response2 = chat_api.chat(info)
            # logger.info(f"\nResponse 2: {response2}") # Already streamed
    except Exception as e:
        logger.critical(f"An error occurred in example usage: {e}", exc_info=True)
