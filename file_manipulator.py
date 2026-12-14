import re
import shlex
import sys
from datetime import datetime

PROGRAM = "python3 file_manipulator.py"
HISTORY_FILE = "history.log"
IGNORE_CASE_OPTION = "--ignore-case"


class CommandError(Exception):
    """利用者に原因を伝えて終了するためのエラー。"""


def read_file(path):
    # newline="" で改行コードの自動変換を止める。変換を許すと、CRLF のファイルが
    # copy や上書き系のコマンドを通るだけで LF に書き換わってしまう
    try:
        with open(path, encoding="utf-8", newline="") as file:
            return file.read()
    except UnicodeDecodeError:
        raise CommandError(f"UTF-8 のテキストファイルとして読めません: {path}") from None


def write_file(path, contents):
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write(contents)


def parse_count(text, minimum):
    try:
        count = int(text)
    except ValueError:
        raise CommandError(f"n には整数を指定してください: {text}") from None
    if count < minimum:
        raise CommandError(f"n には {minimum} 以上の整数を指定してください: {text}")
    return count


def do_reverse(input_path, output_path):
    write_file(output_path, read_file(input_path)[::-1])


def do_copy(input_path, output_path):
    write_file(output_path, read_file(input_path))


def do_duplicate_contents(input_path, n):
    # 0 以下を通すと中身が空になったファイルで上書きされてしまうので、1 以上に限る
    count = parse_count(n, minimum=1)
    write_file(input_path, read_file(input_path) * count)


def do_replace_string(input_path, needle, new_string, option=None):
    if option not in (None, IGNORE_CASE_OPTION):
        raise CommandError(
            f"知らないオプションです: {option}\n"
            f"使えるのは、最後の引数として付ける {IGNORE_CASE_OPTION} だけです"
        )

    # 空文字は全ての文字の間に一致するので、通すとファイル全体に new_string が挟まってしまう
    if needle == "":
        raise CommandError("needle には 1 文字以上の文字列を指定してください")

    contents = read_file(input_path)
    if option == IGNORE_CASE_OPTION:
        # needle も new_string もただの文字列として扱う。new_string を関数で渡すのは、
        # そのまま渡すと \1 や \n が正規表現の置換記法として解釈されるため
        replaced = re.sub(
            re.escape(needle), lambda match: new_string, contents, flags=re.IGNORECASE
        )
    else:
        replaced = contents.replace(needle, new_string)
    write_file(input_path, replaced)


def do_line_count(path):
    print(len(read_file(path).splitlines()))


def do_head(path, n):
    count = parse_count(n, minimum=0)
    lines = read_file(path).splitlines(keepends=True)
    print("".join(lines[:count]), end="")


# サブコマンド名: (実行する関数, 引数の最小個数, 最大個数, 引数の書き方, 説明)
COMMANDS = {
    "reverse": (
        do_reverse, 2, 2, "<inputpath> <outputpath>",
        "inputpath の中身を逆順にして outputpath に書き出す",
    ),
    "copy": (
        do_copy, 2, 2, "<inputpath> <outputpath>",
        "inputpath を outputpath に複製する",
    ),
    "duplicate-contents": (
        do_duplicate_contents, 2, 2, "<inputpath> <n>",
        "inputpath の中身を n 回繰り返したもので上書きする",
    ),
    "replace-string": (
        do_replace_string, 3, 4, f"<inputpath> <needle> <newstring> [{IGNORE_CASE_OPTION}]",
        "inputpath の中の needle を全て newstring に置き換えて上書きする"
        f"（{IGNORE_CASE_OPTION} で大文字小文字を無視）",
    ),
    "line-count": (
        do_line_count, 1, 1, "<path>",
        "path の行数を表示する",
    ),
    "head": (
        do_head, 2, 2, "<path> <n>",
        "path の先頭 n 行を表示する",
    ),
}


def build_help():
    lines = [f"使い方: {PROGRAM} <サブコマンド> <引数...>", "", "サブコマンド:"]
    for name, (_, _, _, usage, description) in COMMANDS.items():
        lines.append(f"  {name} {usage}")
        lines.append(f"      {description}")
    lines.append("  help")
    lines.append("      この説明を表示する")
    return "\n".join(lines)


def run_command(command, args):
    if command not in COMMANDS:
        raise CommandError(
            f"知らないサブコマンドです: {command}\n"
            f"{PROGRAM} help でサブコマンドの一覧を表示できます"
        )

    function, min_args, max_args, usage, _ = COMMANDS[command]
    if not min_args <= len(args) <= max_args:
        raise CommandError(f"引数の数が合いません\n使い方: {PROGRAM} {command} {usage}")

    try:
        function(*args)
    except FileNotFoundError as error:
        raise CommandError(f"ファイルまたはフォルダが見つかりません: {error.filename}") from None
    except OSError as error:
        # フォルダを指定した、権限がない、など。細かい原因は OS のメッセージで伝える
        raise CommandError(
            f"ファイルを読み書きできません: {error.filename}（{error.strerror}）"
        ) from None


def save_history(args, succeeded):
    executed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    result = "成功" if succeeded else "失敗"
    # 空白を含む引数があっても区切りを読み取れるよう、シェルに打ち込める形で残す
    with open(HISTORY_FILE, "a", encoding="utf-8") as file:
        file.write(f"{executed_at}, 結果: {result}, コマンド: {shlex.join(args)}\n")


def main(argv):
    if len(argv) < 2:
        print(build_help(), file=sys.stderr)
        return 1

    command, args = argv[1], argv[2:]
    if command == "help":
        print(build_help())
        return 0

    try:
        run_command(command, args)
        succeeded = True
    except CommandError as error:
        print(error, file=sys.stderr)
        succeeded = False

    save_history(argv[1:], succeeded)
    return 0 if succeeded else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
