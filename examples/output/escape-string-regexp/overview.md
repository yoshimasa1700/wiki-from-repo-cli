# escape-string-regexp の概要

対象版 `a7f7dabaf336bda98d2166848af15d9168b10bcf`

## 目的と入口

escape-string-regexp は、入力文字列を正規表現のパターンにリテラルとして組み込めるよう、特殊文字をエスケープする JavaScript パッケージです。ES モジュールの公開入口は index.js で、escapeStringRegexp をデフォルトでエクスポートします。

[readme.md L1–27](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/readme.md#L1-L27) · [package.json L1–32](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/package.json#L1-L32) · [index.js L1–11](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/index.js#L1-L11)

## 入力と変換処理

escapeStringRegexp は文字列を受け取り、それ以外の値には TypeError を投げます。文字列内のバックスラッシュや括弧など、対象となる特殊文字の前にバックスラッシュを付け、ハイフンは Unicode フラグ付きの正規表現でも使えるように \\x2d に置き換えます。

[index.js L1–11](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/index.js#L1-L11) · [test.js L1–23](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/test.js#L1-L23)

## 戻り値と挿入位置

戻り値はエスケープ済みの文字列で、new RegExp() に渡したり、文字クラスなどパターンの途中に挿入したりできます。エスケープは最小限なので、\\0 や \\c の直後に挿入すると、前後のトークンの解釈が変わる場合があります。

[readme.md L1–27](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/readme.md#L1-L27) · [index.js L1–11](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/index.js#L1-L11)

## テスト

テストスクリプトは XO、AVA、tsd を順に実行します。提示された AVA テストは、特殊文字の変換結果、PCRE 互換を意図したハイフンの \\x2d への変換、Unicode フラグ付きの正規表現でハイフンに一致することを検証します。テストの実行結果は提供資料では確認できません。

[package.json L1–32](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/package.json#L1-L32) · [test.js L1–23](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/test.js#L1-L23)
