# prettyBytes(1337) の戻り値は何ですか？ 既定の単位と丸め方も教えてください。
<!-- wiki-ledger-settings: 26ea2552ab95a4756837d80d711247b99b0eead86eea05a31a89ac993f6e1d3f -->

対象版 `a35ed21bb4169c0bf40942ffa2987a06b8cd2854`

## 戻り値と既定の単位

`prettyBytes(1337)` は文字列 `"1.34 kB"` を返します。既定では 1000 バイトを 1 kB とする 10 進のバイト単位を使うため、1337 バイトは丸める前には 1.337 kB です。

[readme.md L1–32](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/readme.md#L1-L32) · [index.js L225–256](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L225-L256) · [index.js L129–160](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L129-L160)

## 丸め方

小数桁数を指定しなければ、換算後の値を `Number#toPrecision` で有効数字 3 桁に丸めます。整数部が 4 桁以上なら、その桁数を使います。この例では 1.337 が 1.34 になります。

[index.js L257–287](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/index.js#L257-L287) · [readme.md L129–160](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/readme.md#L129-L160)
