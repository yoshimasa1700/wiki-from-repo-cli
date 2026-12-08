# roman コマンドで整数 4 を渡すと、どの関数を通って何が出力されますか？
<!-- wiki-ledger-settings: 9dacd6d41b23fad8804387a29a32b6f98ae9a3f9391141a3ff081be2177c694d -->

対象版 `6c0a134c091df4b63fc60c7e720fe1fb645f521d`

## 結論

`roman 4` を実行すると、標準出力に `IV` が表示され、main の戻り値（終了コード）は 0 です。「IV」という具体的な出力は、実装の対応表と貪欲法から導けます。また、テストの対応表にも (4, 'IV') があります。

[src/roman/__init__.py L33–64](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L33-L64) · [src/roman/__init__.py L65–96](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L65-L96) · [src/tests.py L1–32](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/tests.py#L1-L32) · [src/roman/__init__.py L129–160](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L129-L160)

## 通る関数の順序

pyproject.toml の scripts で `roman` は `roman:main` に対応付けられています。main は parse_args を呼びます。parse_args は位置引数 number を受け取り、`-r` がなければ reverse は False です。そのため main は else 側に進みます。そこで `int('4')` により 4 に変換し、toRoman(4) を呼んで結果を print します。

[pyproject.toml L33–64](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/pyproject.toml#L33-L64) · [src/roman/__init__.py L129–160](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L129-L160)

## toRoman 内の処理

toRoman(4) では、まず int かどうかを確認します。次に 0〜4999 の範囲内かを確認します。4 は両方を満たすので例外にならず、0 の特別扱いにも該当しません。続いて romanNumeralMap を降順に走査します。M から I までのうち、4 以下で最初に一致するのは ('IV', 4) です。ここで result に 'IV' が追加され、n は 0 になります。toRoman は 'IV' を返します。

[src/roman/__init__.py L33–64](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L33-L64) · [src/roman/__init__.py L65–96](https://github.com/zopefoundation/roman/blob/6c0a134c091df4b63fc60c7e720fe1fb645f521d/src/roman/__init__.py#L65-L96)
