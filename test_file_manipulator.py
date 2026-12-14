import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FILE_MANIPULATOR_PY = Path(__file__).parent / "file_manipulator.py"


class FileManipulatorTestCase(unittest.TestCase):
    def setUp(self):
        # 相対パスで読み書きするので、テストごとに空のフォルダで動かす
        workdir = tempfile.TemporaryDirectory()
        self.addCleanup(workdir.cleanup)
        self.workdir = Path(workdir.name)

    def write(self, name, contents):
        # 改行コードを含めて書いた通りの内容にしたいので、バイト列で書き込む
        (self.workdir / name).write_bytes(contents.encode("utf-8"))

    def read(self, name):
        return (self.workdir / name).read_bytes().decode("utf-8")

    def run_command(self, *args):
        return subprocess.run(
            [sys.executable, str(FILE_MANIPULATOR_PY), *args],
            capture_output=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1"},
            cwd=self.workdir,
            timeout=10,
        )

    def run_ok(self, *args):
        result = self.run_command(*args)
        if result.returncode != 0:
            raise AssertionError(f"file_manipulator.py が異常終了しました:\n{result.stderr}")
        return result


class ReverseTest(FileManipulatorTestCase):
    def test_writes_reversed_contents_to_output(self):
        self.write("hello.txt", "Hello World")

        self.run_ok("reverse", "hello.txt", "reversed.txt")

        self.assertEqual(self.read("reversed.txt"), "dlroW olleH")

    def test_keeps_input_file_unchanged(self):
        self.write("hello.txt", "Hello World")

        self.run_ok("reverse", "hello.txt", "reversed.txt")

        self.assertEqual(self.read("hello.txt"), "Hello World")

    def test_reverses_japanese_text_by_character(self):
        self.write("hello.txt", "こんにちは")

        self.run_ok("reverse", "hello.txt", "reversed.txt")

        self.assertEqual(self.read("reversed.txt"), "はちにんこ")


class CopyTest(FileManipulatorTestCase):
    def test_writes_same_contents_to_output(self):
        self.write("hello.txt", "Hello World")

        self.run_ok("copy", "hello.txt", "copied.txt")

        self.assertEqual(self.read("copied.txt"), "Hello World")

    def test_keeps_line_endings_as_they_are(self):
        self.write("crlf.txt", "one\r\ntwo\r\n")

        self.run_ok("copy", "crlf.txt", "copied.txt")

        self.assertEqual(self.read("copied.txt"), "one\r\ntwo\r\n")


class DuplicateContentsTest(FileManipulatorTestCase):
    def test_overwrites_file_with_contents_repeated_n_times(self):
        self.write("hello.txt", "Hello World")

        self.run_ok("duplicate-contents", "hello.txt", "3")

        self.assertEqual(self.read("hello.txt"), "Hello WorldHello WorldHello World")


class ReplaceStringTest(FileManipulatorTestCase):
    def test_overwrites_file_with_needle_replaced(self):
        self.write("copied.txt", "Hello World")

        self.run_ok("replace-string", "copied.txt", "World", "Python")

        self.assertEqual(self.read("copied.txt"), "Hello Python")

    def test_replaces_every_occurrence(self):
        self.write("fruits.txt", "apple, banana, apple")

        self.run_ok("replace-string", "fruits.txt", "apple", "orange")

        self.assertEqual(self.read("fruits.txt"), "orange, banana, orange")


if __name__ == "__main__":
    unittest.main()
