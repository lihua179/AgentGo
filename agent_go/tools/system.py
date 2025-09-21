# -*- coding: utf-8 -*-
"""
@author: Cline
@file: system.py
@time: 2025/7/30 12:30
@describe: 内置的 System 工具集，提供基础功能
"""
import time
from datetime import datetime
from typing import Dict

try:
    from ..tool import logger
except ImportError:
    from tool import logger

def get_time() -> Dict[str, any]:
    """
    获取当前的精确系统时间。
    :return: 一个包含多种格式时间信息的字典。时间按照中国时区计算
    """
    logger.info("Executing 'system.get_time' tool.")
    now = datetime.now()

    return {
        "当前时间": str(now).split('.')[0],
        "时间戳": int(time.time()*1000),
        # "readable": now.strftime("%Y年%m月%d日 %H:%M:%S")
    }

def wait(seconds: int) -> Dict[str, str]:
    """
    指示系统暂停执行指定的秒数。
    :param seconds: 需要等待的秒数。
    :return: 一个表示操作完成的字典。
    """
    logger.info(f"Executing 'system.wait' tool for {seconds} seconds.")
    try:
        # 确保秒数是合理的正整数
        seconds = int(seconds)
        if seconds <= 0:
            raise ValueError("Wait time must be a positive integer.")

        time.sleep(seconds)

        result = f"Successfully waited for {seconds} seconds."
        logger.info(result)
        return {"status": "success", "message": result}
    except (ValueError, TypeError) as e:
        error_message = f"Invalid input for wait tool: {e}"
        logger.error(error_message)
        return {"status": "error", "message": error_message}
