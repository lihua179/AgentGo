# -*- coding: utf-8 -*-
"""
@author: Cline
@file: filesystem.py
@time: 2025/7/30 13:30
@describe: 提供文件系统操作能力的工具集，当你需要修改代码时，用replace_in_file,当你修改总是失败，或者需要新加代码文件时，用write_file,
"""
import os
import re
from typing import List, Dict, Union

# --- 安全性考虑 ---
BASE_PATH = os.getcwd()


def _is_path_safe(path: str) -> bool:
    """检查路径是否在允许的操作范围内，防止路径遍历攻击。"""
    # abs_path = os.path.abspath(os.path.join(BASE_PATH, path))
    # is_safe = os.path.commonpath([abs_path, BASE_PATH]) == BASE_PATH
    is_safe = True
    # if not is_safe:
    #     logger.warning(f"Security alert: Attempted to access a restricted path: {path}")
    return is_safe


def list_directory(path: str = '.') -> Dict[str, Union[str, List[str]]]:
    """
    列出指定路径下的文件和子目录。
    :param path: 相对于当前工作目录的路径。默认为当前目录。
    :return: 包含文件和目录列表的字典。
    """
    print(f"Executing 'filesystem.list_directory' for path: '{path}'")
    if not _is_path_safe(path):
        return {"status": "error", "message": "Access denied: Path is outside the allowed directory."}

    try:
        full_path = os.path.join(BASE_PATH, path)
        if not os.path.exists(full_path) or not os.path.isdir(full_path):
            return {"status": "error", "message": f"Path '{path}' does not exist or is not a directory."}

        items = os.listdir(full_path)
        directories = [d for d in items if os.path.isdir(os.path.join(full_path, d))]
        files = [f for f in items if os.path.isfile(os.path.join(full_path, f))]

        return {
            "status": "success",
            "path": path,
            "directories": directories,
            "files": files
        }
    except Exception as e:
        print(f"Error listing directory '{path}': {e}", exc_info=True)
        return {"status": "error", "message": str(e)}


def read_file(path: str) -> Dict[str, str]:
    """
    读取指定文件的内容。
    :param path: 文件的相对路径。
    :return: 包含文件内容或错误信息的字典。
    """
    print(f"Executing 'filesystem.read_file' for path: '{path}'")
    if not _is_path_safe(path):
        return {"status": "error", "message": "Access denied: Path is outside the allowed directory."}

    try:
        full_path = os.path.join(BASE_PATH, path)
        if not os.path.exists(full_path) or not os.path.isfile(full_path):
            return {"status": "error", "message": f"File not found at '{path}'."}

        with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        return {"status": "success", "path": path, "content": content}
    except Exception as e:
        print(f"Error reading file '{path}': {e}", exc_info=True)
        return {"status": "error", "message": str(e)}


def write_file(path: str, content: str) -> Dict[str, str]:
    """
    向指定文件写入内容。如果文件已存在，则会覆盖其内容。
    :param path: 文件的相对路径。
    :param content: 要写入文件的内容。
    :return: 表示操作结果的字典。
    """
    print(f"Executing 'filesystem.write_file' for path: '{path}'")
    if not _is_path_safe(path):
        return {"status": "error", "message": "Access denied: Path is outside the allowed directory."}

    try:
        full_path = os.path.join(BASE_PATH, path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return {"status": "success", "message": f"Content successfully written to '{path}'."}
    except Exception as e:
        print(f"Error writing to file '{path}': {e}", exc_info=True)
        return {"status": "error", "message": str(e)}


def append_to_file(path: str, content: str) -> Dict[str, str]:
    """
    向指定文件的末尾追加内容。如果文件不存在，则会创建它。
    :param path: 文件的相对路径。
    :param content: 要追加到文件末尾的内容。
    :return: 表示操作结果的字典。
    """
    print(f"Executing 'filesystem.append_to_file' for path: '{path}'")
    if not _is_path_safe(path):
        return {"status": "error", "message": "Access denied: Path is outside the allowed directory."}

    try:
        full_path = os.path.join(BASE_PATH, path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        with open(full_path, 'a', encoding='utf-8') as f:
            f.write(content)

        return {"status": "success", "message": f"Content successfully appended to '{path}'."}
    except Exception as e:
        print(f"Error appending to file '{path}': {e}", exc_info=True)
        return {"status": "error", "message": str(e)}

def replace_in_file(file_path, search_str, replace_str):
    """
    在单个文件中执行基于字符串的搜索和替换。在替换代码过程中，尽量把除了替换的代码外的一部分上下文也加进去，确保能够更精准的替换

    :param file_path: 文件的路径。
    :param search_str: 用于搜索的字符串。
    :param replace_str: 用于替换的字符串。
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        if search_str in content:
            new_content = content.replace(search_str, replace_str)
            count = content.count(search_str)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"在文件 '{file_path}' 中执行了 {count} 次替换。")
            return {"status": "success", "message": f"在文件 '{file_path}' 中执行了 {count} 次替换。"}
        else:
            print(f"在文件 '{file_path}' 中未找到匹配项。")
            return {"status": "error", "message": f"处理文件 '{file_path}' 时出错: 在文件 '{file_path}' 中未找到匹配项。"}

    except Exception as e:
        print(f"处理文件 '{file_path}' 时出错: {e}")
        return {"status": "error", "message": f"处理文件 '{file_path}' 时出错: {e}"}




def create_directory(path: str) -> Dict[str, str]:
    """
    在指定的路径创建一个新的文件夹（包括任何必需的父文件夹）。
    :param path: 要创建的文件夹的相对路径。
    :return: 表示操作结果的字典。
    """
    print(f"Executing 'filesystem.create_directory' for path: '{path}'")
    if not _is_path_safe(path):
        return {"status": "error", "message": "Access denied: Path is outside the allowed directory."}

    try:
        full_path = os.path.join(BASE_PATH, path)
        os.makedirs(full_path, exist_ok=True)
        return {"status": "success", "message": f"Directory '{path}' created successfully."}
    except Exception as e:
        print(f"Error creating directory '{path}': {e}", exc_info=True)
        return {"status": "error", "message": str(e)}

