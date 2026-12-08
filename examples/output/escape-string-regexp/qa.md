# foo - bar のハイフンは、実際の返り値では何文字になりますか？ その文字を順に教えてください。
<!-- wiki-ledger-settings: 9dacd6d41b23fad8804387a29a32b6f98ae9a3f9391141a3ff081be2177c694d -->

対象版 `a7f7dabaf336bda98d2166848af15d9168b10bcf`

## 回答

ハイフンは返り値では4文字の `\x2d` になります。順に、バックスラッシュ `\`、小文字の `x`、数字の `2`、小文字の `d` です。結果は `foo \x2d bar` です。

[index.js L1–11](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/index.js#L1-L11) · [test.js L1–23](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/test.js#L1-L23)

## 根拠と表記上の注意

index.js は `.replace(/-/g, '\\x2d')` と書かれています。JavaScript の文字列リテラルでは `\\` が1文字のバックスラッシュを表すため、実際の文字列は `\x2d` の4文字です。test.js の期待値 `'foo \\x2d bar'` も同じ内容をソース表記で書いたものです。既存Wikiの `\\x2d` という表記は、バックスラッシュが2つあるように見えますが、ソース表記またはMarkdownのエスケープ表記です。実際の返り値のバックスラッシュは1文字です。

[index.js L1–11](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/index.js#L1-L11) · [test.js L1–23](https://github.com/sindresorhus/escape-string-regexp/blob/a7f7dabaf336bda98d2166848af15d9168b10bcf/test.js#L1-L23)
