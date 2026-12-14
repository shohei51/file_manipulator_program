# File Manipulator Program

テキストファイルの中身を逆順にしたり、複製・繰り返し・置換したりする、コマンドラインのファイル操作プログラムです。
Recursion「Developing Applications」第 4 章のプロジェクトとして作成しました。

## 必要なもの

- Python 3（3.14 で動作確認。標準ライブラリのみ使用）

## 使い方

```
python3 file_manipulator.py <サブコマンド> <引数...>
```

最初の引数（サブコマンド）で、どの処理をするかを選びます。

| サブコマンド                                                      | すること                                             |
| ----------------------------------------------------------------- | ---------------------------------------------------- |
| `reverse <inputpath> <outputpath>`                                | 中身を逆順にして `outputpath` に書き出す             |
| `copy <inputpath> <outputpath>`                                   | `outputpath` に複製する                              |
| `duplicate-contents <inputpath> <n>`                              | 中身を `n` 回繰り返したもので上書きする              |
| `replace-string <inputpath> <needle> <newstring> [--ignore-case]` | `needle` を全て `newstring` に置き換えて上書きする   |
| `line-count <path>`                                               | 行数を表示する                                       |
| `head <path> <n>`                                                 | 先頭 `n` 行を表示する                                |
| `help`                                                            | サブコマンドの一覧を表示する                         |

`Hello World` とだけ書かれた `hello.txt` で試すと、次のようになります。

```
$ python3 file_manipulator.py reverse hello.txt reversed.txt
$ cat reversed.txt
dlroW olleH

$ python3 file_manipulator.py copy hello.txt copied.txt
$ python3 file_manipulator.py replace-string copied.txt World Python
$ cat copied.txt
Hello Python

$ python3 file_manipulator.py duplicate-contents hello.txt 3
$ cat hello.txt
Hello WorldHello WorldHello World
```

## サブコマンドの詳細

### 上書きするもの・しないもの

- `reverse` と `copy` は `outputpath` に書き出します。元のファイルは変わりません。
- `duplicate-contents` と `replace-string` は `inputpath` 自身を上書きします。元に戻す機能はありません。
- `line-count` と `head` は画面に表示するだけで、ファイルは変わりません。

### duplicate-contents

中身をそのまま `n` 回つなげます。間に改行は足しません。
`n` は 1 以上の整数だけを受け付けます（0 以下を許すと、ファイルが空で上書きされてしまうため）。

### replace-string

大文字と小文字は区別します。区別せずに置き換えたいときは、最後に `--ignore-case` を付けます。

```
$ cat copied.txt
Hello Python
$ python3 file_manipulator.py replace-string copied.txt PYTHON Recursion --ignore-case
$ cat copied.txt
Hello Recursion
```

- `needle` も `newstring` も、書いた通りの文字列として扱います（`.` や `\1` のような記号に特別な意味はありません）。
- `--ignore-case` は最後の引数として付けたときだけ有効です。
- 空の `needle` は受け付けません。

### line-count / head

```
$ cat lines.txt
one
two
three
$ python3 file_manipulator.py line-count lines.txt
3
$ python3 file_manipulator.py head lines.txt 2
one
two
```

- `line-count` は、末尾に改行がない最後の行も 1 行と数えます。空のファイルは 0 です。
- `head` の `n` は 0 以上の整数です。行数より大きい `n` を指定すると、ファイル全体を表示します。

## うまくいかないとき

使い方を間違えると、原因を表示して終了します（終了コード 1）。このときファイルは書き換えません。

```
$ python3 file_manipulator.py reverse hello.txt
引数の数が合いません
使い方: python3 file_manipulator.py reverse <inputpath> <outputpath>

$ python3 file_manipulator.py copy nothing.txt x.txt
ファイルまたはフォルダが見つかりません: nothing.txt

$ python3 file_manipulator.py duplicate-contents hello.txt abc
n には整数を指定してください: abc

$ python3 file_manipulator.py shuffle hello.txt
知らないサブコマンドです: shuffle
python3 file_manipulator.py help でサブコマンドの一覧を表示できます
```

## 扱えるファイル

- UTF-8 のテキストファイルが対象です。UTF-8 として読めないファイル（画像や Shift_JIS のファイルなど）はエラーになり、書き換えません。
- 改行コード（LF / CRLF）は変換せず、元のまま保ちます。

## 実行記録

1 回実行するごとに、実行したフォルダの `history.log` に日時・結果・実行内容が 1 行追記されます。失敗した実行も残ります。

```
2026-12-14 20:54:48, 結果: 成功, コマンド: reverse hello.txt reversed.txt
2026-12-14 20:54:49, 結果: 失敗, コマンド: copy nothing.txt x.txt
```

`help` と、サブコマンドを付けなかった実行は記録しません。

## テスト

```
python3 -m unittest
```
