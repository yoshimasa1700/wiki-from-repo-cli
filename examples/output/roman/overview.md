# roman の概要

対象版 `6c0a134c091df4b63fc60c7e720fe1fb645f521d`

## 用途と入口

roman は整数とローマ数字を相互変換する Python 3.10 以上向けのライブラリです。Python では `roman.toRoman` と `roman.fromRoman` を呼び出します。インストール時に登録される `roman` コマンドの入口は `roman.main` です。

[README.rst L1–32](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/README.rst#L1-L32) · [README.rst L33–49](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/README.rst#L33-L49) · [pyproject.toml L1–32](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/pyproject.toml#L1-L32) · [pyproject.toml L33–64](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/pyproject.toml#L33-L64)

## 整数からローマ数字へ

`toRoman` は 0〜4999 の整数を受け取り、ローマ数字の文字列を返します。0 は `N` に変換します。正の値は、`M` や `CM` などの対応表を値の大きい順にたどり、残りから値を引くたびに対応する記号を結果に追加します。整数型以外には `NotIntegerError`、範囲外には `OutOfRangeError` を送出します。

[src/roman/__init__.py L33–64](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L33-L64) · [src/roman/__init__.py L65–96](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L65-L96)

## ローマ数字から整数へ

`fromRoman` は入力文字列を大文字にそろえ、既定では `N` を 0 として扱います。空の入力や正規表現に一致しない入力には `InvalidRomanNumeralError` を送出します。検証を通った文字列は、対応表に従って先頭から記号を読み取り、その値の合計を整数として返します。

[src/roman/__init__.py L65–96](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L65-L96) · [src/roman/__init__.py L97–128](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L97-L128) · [src/roman/__init__.py L129–160](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L129-L160) · [src/roman/__init__.py L33–64](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L33-L64)

## CLI の入力と出力

`main` は位置引数を1つ受け取ります。通常は引数を `int` で整数に変換して `toRoman` に渡し、`-r` または `--reverse` を指定すると文字列を `fromRoman` に渡します。変換結果を標準出力に表示し、成功時は 0 を返します。

[src/roman/__init__.py L129–160](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L129-L160)

## テスト

`unittest` のテストは、0 と `N` や 4 と `IV` を含む対応表を使って両方向の変換を検証します。範囲外や型違いの入力、不正なローマ数字、`special_case=False` での `n` の拒否も対象です。CLI のテストは `main` を直接呼び、両方向の標準出力と正常終了の戻り値を確認し、逆変換では小文字入力も検証します。今回のテスト実行結果は未確認です。

[src/tests.py L1–32](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/tests.py#L1-L32) · [src/tests.py L33–64](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/tests.py#L33-L64) · [src/tests.py L65–91](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/tests.py#L65-L91)
