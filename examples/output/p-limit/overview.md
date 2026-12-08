# p-limit の概要

対象版 `a8a6fbec4e0e866d6d779b10889bb4f5567e70eb`

## 目的と入口

p-limit は、Promise を返す関数や非同期関数の同時実行数を制限するライブラリです。README は Node.js とブラウザーでの利用を案内しています。パッケージは ESM 形式で、実行時の入口は index.js、型定義の入口は index.d.ts です。Node.js の要件は 20 以上です。

[readme.md L1–32](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/readme.md#L1-L32) · [package.json L1–32](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/package.json#L1-L32)

## 入力と戻り値

デフォルトエクスポートの pLimit は、同時実行上限を数値で受け取るか、concurrency と任意の rejectOnClear を含むオプションオブジェクトを受け取ります。上限には正の整数または Infinity を指定でき、rejectOnClear の既定値は false です。返された limit に関数と引数を渡すと、その呼び出しの結果やエラーを受け取る Promise が返ります。名前付きエクスポートの limitFunction は、指定した関数を独自の同時実行上限付きで繰り返し呼び出せるようにします。

[index.js L1–32](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L1-L32) · [index.js L33–64](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L33-L64) · [index.js L129–148](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L129-L148) · [readme.md L33–64](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/readme.md#L33-L64) · [index.js L65–96](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L65-L96)

## キューと同時実行数

limit は呼び出しを yocto-queue に登録します。実行中の件数が上限を下回ると、キューの先頭から取り出し、非同期コンテキストを保つために内部 Promise を経由して関数を実行します。成功時も失敗時も実行中の件数を減らし、次の待機処理を開始できるか確認します。実行中と待機中の件数は activeCount と pendingCount で取得でき、concurrency を変更すると、マイクロタスクで新しい上限に空きがある分だけ待機処理を開始します。

[index.js L1–32](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L1-L32) · [index.js L33–64](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L33-L64) · [index.js L65–96](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L65-L96) · [index.js L97–128](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L97-L128)

## 一括処理と待機キューの消去

limit.map は各要素の値とインデックスをマッパーに渡し、同じ同時実行上限で処理した結果を入力順の配列として返します。入力の反復中に例外が出ると、返した Promise はそのエラーで拒否され、登録済みの処理は実行を続けます。clearQueue() の対象は待機中の呼び出しに限られます。rejectOnClear が有効なら待機中の Promise は AbortError で拒否され、既定設定では未解決のまま残ります。

[readme.md L161–183](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/readme.md#L161-L183) · [readme.md L97–128](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/readme.md#L97-L128) · [test.js L257–288](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L257-L288) · [index.js L65–96](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L65-L96) · [readme.md L65–96](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/readme.md#L65-L96) · [index.js L97–128](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L97-L128) · [test.js L353–384](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L353-L384)

## テストの根拠

テストスクリプトは XO、AVA、tsd を順に実行します。提示された AVA テストには、上限 1 での直列実行、複数タスクでの上限遵守、非同期コンテキストの保持、実行中の上限変更、limitFunction の上限遵守、map の順序と反復エラー時の挙動を検証するケースがあります。clearQueue() による AbortError を検証するケースは Node.js 20 系でスキップされます。並行実行のテストには、名前が `concurrency: 4` で設定値が 5 のケースがあります。テストの実行結果は提供された原資料では未確認です。

[package.json L1–32](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/package.json#L1-L32) · [test.js L1–32](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L1-L32) · [test.js L481–495](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L481-L495) · [test.js L257–288](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L257-L288) · [test.js L33–64](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L33-L64) · [test.js L193–224](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L193-L224) · [test.js L289–320](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L289-L320) · [test.js L353–384](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L353-L384) · [test.js L449–480](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L449-L480)
