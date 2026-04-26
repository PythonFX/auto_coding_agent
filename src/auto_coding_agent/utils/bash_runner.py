"""bash 命令执行工具"""
import subprocess
from typing import Optional, Tuple


class BashRunner:
    """bash 命令执行工具类"""

    @staticmethod
    def run(
        command: str,
        cwd: Optional[str] = None,
        timeout: int = 300,
        capture_output: bool = True,
    ) -> Tuple[int, str, str]:
        """执行 bash 命令

        Args:
            command: 要执行的命令
            cwd: 工作目录
            timeout: 超时时间（秒）
            capture_output: 是否捕获输出

        Returns:
            Tuple[int, str, str]: (返回码, stdout, stderr)
        """
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=cwd,
                capture_output=capture_output,
                text=True,
                timeout=timeout,
            )
            return result.returncode, result.stdout or "", result.stderr or ""
        except subprocess.TimeoutExpired:
            return -1, "", f"Command timed out after {timeout} seconds"
        except Exception as e:
            return -1, "", str(e)

    @staticmethod
    def run_python(
        script: str,
        cwd: Optional[str] = None,
        timeout: int = 300,
    ) -> Tuple[int, str, str]:
        """执行 Python 脚本

        Args:
            script: Python 脚本内容
            cwd: 工作目录
            timeout: 超时时间（秒）

        Returns:
            Tuple[int, str, str]: (返回码, stdout, stderr)
        """
        command = f'python3 -c "{script.replace(chr(34), chr(92) + chr(34))}"'
        return BashRunner.run(command, cwd=cwd, timeout=timeout)

    @staticmethod
    def run_pytest(
        test_paths: str,
        cwd: Optional[str] = None,
        verbose: bool = True,
        timeout: int = 300,
    ) -> Tuple[int, str, str]:
        """运行 pytest 测试

        Args:
            test_paths: 测试文件或目录路径
            cwd: 工作目录
            verbose: 是否 verbose 输出
            timeout: 超时时间（秒）

        Returns:
            Tuple[int, str, str]: (返回码, stdout, stderr)
        """
        verbose_flag = "-v" if verbose else ""
        command = f"pytest {test_paths} {verbose_flag}"
        return BashRunner.run(command, cwd=cwd, timeout=timeout)

    @staticmethod
    def check_file_exists(file_path: str, cwd: Optional[str] = None) -> bool:
        """检查文件是否存在

        Args:
            file_path: 文件路径
            cwd: 工作目录

        Returns:
            文件是否存在
        """
        command = f"test -f {file_path} && echo 'exists' || echo 'not found'"
        returncode, stdout, _ = BashRunner.run(command, cwd=cwd)
        return "exists" in stdout

    @staticmethod
    def create_directory(dir_path: str, cwd: Optional[str] = None) -> bool:
        """创建目录

        Args:
            dir_path: 目录路径
            cwd: 工作目录

        Returns:
            是否创建成功
        """
        command = f"mkdir -p {dir_path}"
        returncode, _, _ = BashRunner.run(command, cwd=cwd)
        return returncode == 0

    @staticmethod
    def list_files(dir_path: str, cwd: Optional[str] = None) -> Tuple[int, str, str]:
        """列出目录中的文件

        Args:
            dir_path: 目录路径
            cwd: 工作目录

        Returns:
            Tuple[int, str, str]: (返回码, stdout, stderr)
        """
        command = f"ls -la {dir_path}"
        return BashRunner.run(command, cwd=cwd)
