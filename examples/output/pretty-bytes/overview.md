# pretty-bytes の概要

対象版 `a35ed21bb4169c0bf40942ffa2987a06b8cd2854`

## 目的と入口

pretty-bytes は、ファイルサイズなどの数値を「1.34 kB」のような読みやすい文字列に変換する JavaScript ライブラリです。パッケージの実行時の入口は index.js のデフォルトエクスポート prettyBytes(number, options) で、型定義は index.d.ts として公開されています。入力は有限の number または bigint で、オプションは省略できます。

[readme.md L1–32](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/readme.md#L1-L32) · [package.json L1–32](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/package.json#L1-L32) · [index.js L193–224](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L193-L224) · [readme.md L33–64](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/readme.md#L33-L64)

## 単位の選択と換算

入力とオプションを検証し、負のゼロをゼロにそろえたうえで、符号と絶対値を求めます。bits でバイト表記とビット表記を選び、binary で基数を既定の 1000 から 1024 に切り替えます。絶対値の大きさから単位を選んで換算し、対数の誤差で単位が一段大きく選ばれた場合は補正します。

[index.js L193–224](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L193-L224) · [index.js L225–256](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L225-L256) · [index.js L257–287](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L257-L287) · [index.js L129–160](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L129-L160) · [index.js L33–64](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L33-L64) · [index.js L161–192](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L161-L192)

## 丸めと出力

既定では有効桁数を少なくとも 3 桁とし、整数部にそれ以上の桁があればその桁数を使います。丸めで次の単位に達した場合は、利用可能な範囲で単位を繰り上げます。小数桁数を指定すると切り捨てを使い、換算後も number の範囲を超える bigint は整数除算の正確な商をもとに整形します。最後に符号、ロケールに応じて整形した数値、区切り、単位を連結し、fixedWidth が指定されていれば左側に空白を足して右寄せします。

[index.js L193–224](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L193-L224) · [index.js L225–256](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L225-L256) · [index.js L257–287](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L257-L287) · [index.js L129–160](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L129-L160) · [readme.md L97–128](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/readme.md#L97-L128) · [index.js L65–96](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L65-L96)

## テスト

package.json の test スクリプトは XO、AVA、tsd を順に実行します。test.js には、不正な入力やオプション、10 進・2 進の単位境界での丸め、巨大な bigint の表示、ロケールによる表記の違い、符号や空白の扱いを検証するテストがあります。小数桁数の不正値をまとめて検証するテストは、Node.js 20 の Intl.NumberFormat の桁数制限を理由にスキップ指定されています。テストの実行結果は提示資料では未確認です。

[package.json L1–32](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/package.json#L1-L32) · [test.js L575–606](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/test.js#L575-L606) · [test.js L33–64](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/test.js#L33-L64) · [test.js L65–96](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/test.js#L65-L96) · [test.js L97–128](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/test.js#L97-L128) · [test.js L161–192](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/test.js#L161-L192) · [test.js L193–224](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/test.js#L193-L224) · [test.js L321–352](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/test.js#L321-L352) · [test.js L417–448](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/test.js#L417-L448)
