# -*- coding: utf-8 -*-
"""
@author: Zed
@file: shell_manager.py
@time: 2025/09/19
@describe: 一个持久化、交互式的 Shell 会话管理器 v5.7，功能完整，支持多种输出模式。
"""
import subprocess
import uuid
import os
import threading
import queue
import time
import signal
from typing import Dict, Any, Optional, List, Iterator

try:
    from ..tool import logger
except (ImportError, ValueError):
    import logging

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)


class _ShellManager:
    """
    管理多个持久化的、交互式的 Shell 会话。
    这是一个内部类，外部应使用暴露的函数式接口。
    """

    def __init__(self):
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        logger.info("ShellManager 已初始化。")

    def _stream_reader(self, stream, output_queue: queue.Queue, history_buffer: List[str], lock: threading.Lock):
        """在一个独立的线程中持续地、逐字符地读取流，并写入队列和历史缓冲区。"""
        try:
            while True:
                char = stream.read(1)
                if not char: break
                output_queue.put(char)
                with lock:
                    history_buffer.append(char)
        except ValueError:
            pass
        finally:
            stream.close()

    def start_session(self, shell_type: str = "default") -> str:
        session_id = str(uuid.uuid4())
        shell_executable = shell_type if shell_type != "default" else ('powershell.exe' if os.name == 'nt' else 'bash')

        try:
            process = subprocess.Popen(
                [shell_executable], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding='utf-8', errors='ignore', bufsize=1,
                shell=False, preexec_fn=os.setsid if os.name != 'nt' else None
            )
            logger.info(f"新的 Shell 会话 '{session_id}' (PID: {process.pid}) 已启动，类型: {shell_executable}")
        except FileNotFoundError:
            logger.error(f"无法启动 Shell: 未找到 '{shell_executable}'。")
            raise

        if os.name == 'nt':
            if 'powershell' in shell_executable:
                process.stdin.write('$OutputEncoding = [System.Text.Encoding]::UTF8\n')
            elif 'cmd' in shell_executable:
                process.stdin.write('chcp 65001\n')
            process.stdin.flush()

        output_queue = queue.Queue()
        history_buffer = []
        lock = threading.Lock()

        threading.Thread(target=self._stream_reader, args=(process.stdout, output_queue, history_buffer, lock),
                         daemon=True).start()
        threading.Thread(target=self._stream_reader, args=(process.stderr, output_queue, history_buffer, lock),
                         daemon=True).start()

        with self._lock:
            self._sessions[session_id] = {
                "process": process,
                "output_queue": output_queue,
                "history_buffer": history_buffer,
                "lock": lock,
                "shell_type": shell_executable,
                "status": "running"
            }
        return session_id

    def write_command(self, session_id: str, command: str):
        with self._lock:
            session = self._sessions.get(session_id)
            if not session or session["status"] != "running": return
            process = session["process"]
            if process.poll() is None:
                original_command = command.strip()
                if original_command.startswith("python ") and "-u" not in original_command.split(" ", 2)[1]:
                    command = f"python -u {original_command.split(' ', 1)[1]}"
                    logger.info(f"已自动修改 Python 命令以实现无缓冲实时输出: {command}")

                logger.debug(f"向会话 '{session_id}' 写入命令: {command}")
                process.stdin.write(command + '\n')
                process.stdin.flush()
            else:
                session["status"] = "terminated"

    def read_all_output(self, session_id: str) -> str:
        """获取指定会话自启动以来的全部输出历史记录。"""
        session = self._sessions.get(session_id)
        if not session: return "错误: 会话不存在。"

        with session["lock"]:
            return "".join(session["history_buffer"])

    def read_latest_output(self, session_id: str) -> str:
        """获取最新的输出快照（自上次读取后）。"""
        session = self._sessions.get(session_id)
        if not session: return "错误: 会话不存在。"

        q = session["output_queue"]
        chars = []
        while not q.empty():
            try:
                chars.append(q.get_nowait())
            except queue.Empty:
                break
        return "".join(chars)

    def run_command(self, session_id: str, command: str, timeout: int = 99999) -> str:
        """执行单条命令并等待其完成，返回干净的输出。"""
        self.read_latest_output(session_id)  # 执行前清理最新输出队列
        marker = str(uuid.uuid4())

        full_command = f"{command}; echo {marker}" if os.name != 'nt' else f"{command} & echo {marker}"
        self.write_command(session_id, full_command)

        output_buffer = ""
        start_time = time.time()

        while time.time() - start_time < timeout:
            output_buffer += self.read_latest_output(session_id)
            if marker in output_buffer:
                return output_buffer.split(marker)[0].rstrip()
            time.sleep(0.1)

        return output_buffer + f"\n--- 错误: 命令执行超时 (超过 {timeout} 秒) ---"

    def stop_session(self, session_id: str):
        with self._lock:
            session = self._sessions.pop(session_id, None)
            if not session: return
            session["status"] = "terminated"
            process = session["process"]
            if process.poll() is None:
                logger.info(f"正在关闭会话 '{session_id}' (PID: {process.pid})")
                try:
                    # 在 Windows 上，使用 taskkill 命令强制杀死整个进程树
                    if os.name == 'nt':
                        subprocess.run(
                            f"taskkill /F /T /PID {process.pid}",
                            check=True, capture_output=True, text=True
                        )
                        logger.info(f"已通过 taskkill 成功关闭进程树 (PID: {process.pid})")
                    else:
                        # 在非 Windows 系统上，使用 os.killpg
                        os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                except (subprocess.CalledProcessError, ProcessLookupError, AttributeError) as e:
                    logger.warning(f"关闭进程树时出错，回退到 kill 单个进程: {e}")
                    process.kill()  # Fallback

    def list_sessions(self) -> Dict[str, str]:
        with self._lock:
            return {sid: data["shell_type"] for sid, data in self._sessions.items() if data["status"] == "running"}


# --- 全局实例和函数式接口 ---
_manager = _ShellManager()


def start_session(shell_type: str = "default") -> str:
    return _manager.start_session(shell_type)


def write_command(session_id: str, command: str):
    """如：执行client客户端 python client.py，或者执行server服务端端 python servert.py"""
    _manager.write_command(session_id, command)


def read_all_output(session_id: str) -> str:
    """
    获取执行命令后全部的输出（从会话开始的完整历史记录）。
    :return: 包含完整历史的字符串。
    """
    return _manager.read_all_output(session_id)


def read_latest_output(session_id: str) -> str:
    """
    获取最新快照部分（自上次读取以来的新输出）。
    :return: 只包含新输出的字符串。
    """
    return _manager.read_latest_output(session_id)


def run_command(session_id: str, command: str, timeout: int = 10) -> str:
    """
    在会话中执行一条命令，并阻塞式地等待其完成，然后返回其完整的、干净的输出。
    :return: 一个包含命令完整输出的字符串。
    """
    return _manager.run_command(session_id, command, timeout)


def stop_session(session_id: str):
    """使用完后powershell后务必调用该函数以安全关闭程序"""
    _manager.stop_session(session_id)


def stop_all_session():
    """当不再使用所有程序后，关闭所有powershell程序"""
    for _session_id, _dtype in list_sessions().items():
        _manager.stop_session(_session_id)
    return True


def list_sessions() -> Dict[str, str]:
    """列出当前所有正在运行的会话。"""
    return _manager.list_sessions()


def handle_signal(signum, frame):
    print(f"接收到关闭进程信号 {signum}, 闭所有powershell程序...")
    stop_all_session()


# 注册信号处理函数
signal.signal(signal.SIGINT, handle_signal)  # Ctrl+C
signal.signal(signal.SIGTERM, handle_signal)  # kill命令默认发送的信号
