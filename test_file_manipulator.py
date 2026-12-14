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

    def run_error(self, *args):
        """失敗するはずのコマンドを動かし、標準エラーの内容を返す。"""
        result = self.run_command(*args)
        self.assertEqual(result.returncode, 1)
        # 利用者に見せるのは原因の説明であって、Python のエラー表示ではない
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def exists(self, name):
        return (self.workdir / name).exists()

    def history(self):
        return self.read("history.log").splitlines()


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

    def test_replaces_only_matching_case_by_default(self):
        self.write("words.txt", "World world WORLD")

        self.run_ok("replace-string", "words.txt", "World", "Python")

        self.assertEqual(self.read("words.txt"), "Python world WORLD")

    def test_ignore_case_replaces_regardless_of_case(self):
        self.write("words.txt", "World world WORLD")

        self.run_ok("replace-string", "words.txt", "world", "Python", "--ignore-case")

        self.assertEqual(self.read("words.txt"), "Python Python Python")

    def test_ignore_case_treats_needle_as_plain_text(self):
        self.write("words.txt", "a.c abc A.C")

        self.run_ok("replace-string", "words.txt", "a.c", "X", "--ignore-case")

        self.assertEqual(self.read("words.txt"), "X abc X")

    def test_ignore_case_treats_new_string_as_plain_text(self):
        self.write("hello.txt", "Hello World")

        self.run_ok("replace-string", "hello.txt", "world", r"\1", "--ignore-case")

        self.assertEqual(self.read("hello.txt"), r"Hello \1")

    def test_rejects_unknown_option(self):
        self.write("hello.txt", "Hello World")

        stderr = self.run_error("replace-string", "hello.txt", "World", "Python", "--verbose")

        self.assertIn("--verbose", stderr)
        self.assertEqual(self.read("hello.txt"), "Hello World")

    def test_rejects_empty_needle_without_touching_file(self):
        # 空文字を探すと全ての文字の間が一致してしまい、ファイル全体に new_string が挟まる
        self.write("hello.txt", "Hello World")

        self.run_error("replace-string", "hello.txt", "", "X")

        self.assertEqual(self.read("hello.txt"), "Hello World")


class LineCountTest(FileManipulatorTestCase):
    def test_prints_number_of_lines(self):
        self.write("lines.txt", "one\ntwo\nthree\n")

        result = self.run_ok("line-count", "lines.txt")

        self.assertEqual(result.stdout, "3\n")

    def test_counts_last_line_without_newline(self):
        self.write("hello.txt", "Hello World")

        result = self.run_ok("line-count", "hello.txt")

        self.assertEqual(result.stdout, "1\n")

    def test_prints_zero_for_empty_file(self):
        self.write("empty.txt", "")

        result = self.run_ok("line-count", "empty.txt")

        self.assertEqual(result.stdout, "0\n")


class HeadTest(FileManipulatorTestCase):
    def test_prints_first_n_lines(self):
        self.write("lines.txt", "one\ntwo\nthree\nfour\n")

        result = self.run_ok("head", "lines.txt", "2")

        self.assertEqual(result.stdout, "one\ntwo\n")

    def test_prints_whole_file_when_n_exceeds_line_count(self):
        self.write("lines.txt", "one\ntwo")

        result = self.run_ok("head", "lines.txt", "10")

        self.assertEqual(result.stdout, "one\ntwo")

    def test_prints_nothing_when_n_is_zero(self):
        self.write("lines.txt", "one\ntwo\n")

        result = self.run_ok("head", "lines.txt", "0")

        self.assertEqual(result.stdout, "")

    def test_rejects_non_integer_n(self):
        self.write("lines.txt", "one\ntwo\n")

        stderr = self.run_error("head", "lines.txt", "abc")

        self.assertIn("abc", stderr)

    def test_rejects_negative_n(self):
        self.write("lines.txt", "one\ntwo\n")

        stderr = self.run_error("head", "lines.txt", "-1")

        self.assertIn("-1", stderr)


class HelpTest(FileManipulatorTestCase):
    USAGES = [
        "reverse <inputpath> <outputpath>",
        "copy <inputpath> <outputpath>",
        "duplicate-contents <inputpath> <n>",
        "replace-string <inputpath> <needle> <newstring> [--ignore-case]",
        "line-count <path>",
        "head <path> <n>",
        "help",
    ]

    def test_help_prints_every_subcommand_with_its_arguments(self):
        result = self.run_ok("help")

        for usage in self.USAGES:
            with self.subTest(usage=usage):
                self.assertIn(usage, result.stdout)

    def test_shows_help_as_error_when_subcommand_is_missing(self):
        stderr = self.run_error()

        for usage in self.USAGES:
            with self.subTest(usage=usage):
                self.assertIn(usage, stderr)


class ValidationTest(FileManipulatorTestCase):
    def test_shows_usage_when_arguments_are_missing(self):
        self.write("hello.txt", "Hello World")

        stderr = self.run_error("reverse", "hello.txt")

        self.assertIn("reverse <inputpath> <outputpath>", stderr)

    def test_shows_usage_when_arguments_are_too_many(self):
        self.write("hello.txt", "Hello World")

        stderr = self.run_error("copy", "hello.txt", "copied.txt", "extra.txt")

        self.assertIn("copy <inputpath> <outputpath>", stderr)
        self.assertFalse(self.exists("copied.txt"))

    def test_rejects_unknown_subcommand(self):
        self.write("hello.txt", "Hello World")

        stderr = self.run_error("shuffle", "hello.txt")

        self.assertIn("shuffle", stderr)

    def test_reports_missing_input_file(self):
        stderr = self.run_error("reverse", "missing.txt", "reversed.txt")

        self.assertIn("missing.txt", stderr)
        self.assertFalse(self.exists("reversed.txt"))

    def test_reports_folder_given_as_file(self):
        (self.workdir / "folder").mkdir()

        stderr = self.run_error("line-count", "folder")

        self.assertIn("folder", stderr)

    def test_reports_non_utf8_file_without_touching_it(self):
        shift_jis_bytes = "こんにちは".encode("shift_jis")
        (self.workdir / "sjis.txt").write_bytes(shift_jis_bytes)

        stderr = self.run_error("replace-string", "sjis.txt", "a", "b")

        self.assertIn("sjis.txt", stderr)
        self.assertEqual((self.workdir / "sjis.txt").read_bytes(), shift_jis_bytes)

    def test_duplicate_contents_rejects_invalid_n_without_touching_file(self):
        # 0 以下を通すと中身が空で上書きされてしまうので、1 以上だけを受け付ける
        for n in ["abc", "2.5", "0", "-1"]:
            with self.subTest(n=n):
                self.write("hello.txt", "Hello World")

                stderr = self.run_error("duplicate-contents", "hello.txt", n)

                self.assertIn(n, stderr)
                self.assertEqual(self.read("hello.txt"), "Hello World")


class HistoryLogTest(FileManipulatorTestCase):
    TIMESTAMP = r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}"

    def test_records_datetime_and_command_on_success(self):
        self.write("hello.txt", "Hello World")

        self.run_ok("reverse", "hello.txt", "reversed.txt")

        lines = self.history()
        self.assertEqual(len(lines), 1)
        self.assertRegex(
            lines[0], rf"^{self.TIMESTAMP}, 結果: 成功, コマンド: reverse hello\.txt reversed\.txt$"
        )

    def test_appends_one_line_per_run(self):
        self.write("hello.txt", "Hello World")

        self.run_ok("copy", "hello.txt", "copied.txt")
        self.run_ok("duplicate-contents", "copied.txt", "2")

        lines = self.history()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].endswith("コマンド: copy hello.txt copied.txt"))
        self.assertTrue(lines[1].endswith("コマンド: duplicate-contents copied.txt 2"))

    def test_records_failed_run_as_failure(self):
        self.run_error("reverse", "missing.txt", "reversed.txt")

        lines = self.history()
        self.assertEqual(len(lines), 1)
        self.assertRegex(
            lines[0], rf"^{self.TIMESTAMP}, 結果: 失敗, コマンド: reverse missing\.txt reversed\.txt$"
        )

    def test_quotes_argument_containing_space(self):
        # 空白入りの引数をそのまま並べると、どこが引数の区切りか記録から読み取れなくなる
        self.write("hello.txt", "Hello World")

        self.run_ok("replace-string", "hello.txt", "Hello World", "Bye")

        self.assertTrue(
            self.history()[0].endswith("コマンド: replace-string hello.txt 'Hello World' Bye")
        )

    def test_does_not_record_help(self):
        self.run_ok("help")

        self.assertFalse(self.exists("history.log"))


if __name__ == "__main__":
    unittest.main()
