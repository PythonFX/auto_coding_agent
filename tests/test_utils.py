"""工具类测试"""
import os
import tempfile

from auto_coding_agent.utils.file_writer import FileWriter
from auto_coding_agent.utils.bash_runner import BashRunner


class TestFileWriter:
    """测试 FileWriter 类"""

    def test_write_md(self):
        """测试写入 Markdown 文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, "test.md")
            content = "# Test\n\nHello World"

            result = FileWriter.write_md(file_path, content)
            assert result is True
            assert os.path.exists(file_path)

            with open(file_path, "r") as f:
                assert f.read() == content

    def test_write_md_no_overwrite(self):
        """测试不覆盖已存在的文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, "test.md")

            FileWriter.write_md(file_path, "First")
            result = FileWriter.write_md(file_path, "Second", overwrite=False)

            assert result is False

            with open(file_path, "r") as f:
                assert f.read() == "First"

    def test_read_md(self):
        """测试读取 Markdown 文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, "test.md")
            content = "# Test\n\nHello"

            with open(file_path, "w") as f:
                f.write(content)

            result = FileWriter.read_md(file_path)
            assert result == content

    def test_read_md_not_exists(self):
        """测试读取不存在的文件"""
        result = FileWriter.read_md("/nonexistent/file.md")
        assert result is None

    def test_append_md(self):
        """测试追加内容到 Markdown 文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, "test.md")

            FileWriter.write_md(file_path, "# Original")
            FileWriter.append_md(file_path, "\n\n# Appended")

            with open(file_path, "r") as f:
                content = f.read()
                assert "# Original" in content
                assert "# Appended" in content

    def test_create_design_doc(self):
        """测试创建设计文档"""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, "design.md")

            result = FileWriter.create_design_doc(
                file_path=file_path,
                title="Test Design",
                content="## Section 1\n\nContent here",
                module_name="TestModule",
                task_name="TestTask",
            )

            assert result is True
            assert os.path.exists(file_path)

            with open(file_path, "r") as f:
                content = f.read()
                assert "# Test Design" in content
                assert "TestModule" in content
                assert "TestTask" in content


class TestBashRunner:
    """测试 BashRunner 类"""

    def test_run_simple_command(self):
        """测试运行简单命令"""
        returncode, stdout, stderr = BashRunner.run("echo 'hello'")
        assert returncode == 0
        assert "hello" in stdout

    def test_run_with_cwd(self):
        """测试指定工作目录"""
        returncode, stdout, stderr = BashRunner.run("pwd", cwd="/tmp")
        assert returncode == 0
        assert "/tmp" in stdout

    def test_run_with_timeout(self):
        """测试命令超时"""
        returncode, stdout, stderr = BashRunner.run("sleep 10", timeout=1)
        assert returncode == -1
        assert "timed out" in stderr

    def test_check_file_exists(self):
        """测试检查文件是否存在"""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, "test.txt")
            with open(file_path, "w") as f:
                f.write("test")

            assert BashRunner.check_file_exists(file_path) is True
            assert BashRunner.check_file_exists("/nonexistent/file.txt") is False

    def test_create_directory(self):
        """测试创建目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            new_dir = os.path.join(tmpdir, "new", "nested", "dir")

            result = BashRunner.create_directory(new_dir)
            assert result is True
            assert os.path.exists(new_dir)
