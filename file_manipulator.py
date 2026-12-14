import sys


def read_file(path):
    # newline="" で改行コードの自動変換を止める。変換を許すと、CRLF のファイルが
    # copy や上書き系のコマンドを通るだけで LF に書き換わってしまう
    with open(path, encoding="utf-8", newline="") as file:
        return file.read()


def write_file(path, contents):
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write(contents)


def do_reverse(input_path, output_path):
    write_file(output_path, read_file(input_path)[::-1])


def do_copy(input_path, output_path):
    write_file(output_path, read_file(input_path))


def do_duplicate_contents(input_path, n):
    write_file(input_path, read_file(input_path) * int(n))


def do_replace_string(input_path, needle, new_string):
    write_file(input_path, read_file(input_path).replace(needle, new_string))


def main():
    command = sys.argv[1]
    args = sys.argv[2:]

    if command == "reverse":
        do_reverse(args[0], args[1])
    elif command == "copy":
        do_copy(args[0], args[1])
    elif command == "duplicate-contents":
        do_duplicate_contents(args[0], args[1])
    elif command == "replace-string":
        do_replace_string(args[0], args[1], args[2])


if __name__ == "__main__":
    main()
