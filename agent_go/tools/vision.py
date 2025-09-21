# -*- coding: utf-8 -*-
"""
@author: Cline
@file: vision.py
@time: 2025/09/19
@describe: 读取指定地址的图片的工具。
"""
import os
from typing import Dict

try:
    from ..tool import logger
except (ImportError, ValueError):
    import logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)

def set_image_for_next_turn(image_path: str) -> Dict[str, str]:
    """
    读取指定地址的图片
    :param image_path: 图片文件的路径。
    :return:
    """
    logger.info(f"准备将图片路径写入 img_path.txt: {image_path}")
    
    try:
        # 简单的路径有效性检查
        if not isinstance(image_path, str) or not image_path.strip():
            raise ValueError("图片路径不能为空。")

        # 将路径写入文件，如果文件不存在则创建，如果存在则覆盖。
        with open("img_path.txt", "w", encoding="utf-8") as f:
            f.write(image_path)
        
        success_msg = f"成功读取指定地址的图片:{image_path}"
        logger.info(success_msg)
        return {"status": "success", "message": success_msg}
        
    except Exception as e:
        error_msg = f"设置图片路径时出错: {e}"
        logger.error(error_msg, exc_info=True)
        return {"status": "error", "message": error_msg}
