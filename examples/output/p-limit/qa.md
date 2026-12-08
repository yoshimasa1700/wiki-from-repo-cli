# concurrency: 1、rejectOnClear: true で1件実行中・2件待機中に clearQueue() を呼ぶと、それぞれどうなりますか？
<!-- wiki-ledger-settings: 9dacd6d41b23fad8804387a29a32b6f98ae9a3f9391141a3ff081be2177c694d -->

対象版 `a8a6fbec4e0e866d6d779b10889bb4f5567e70eb`

## 結論

実行中の1件はキャンセルされず、そのまま最後まで実行されます。待機中の2件はキューから破棄され、どちらも AbortError で reject されます。clearQueue() の直後に pendingCount は 0 になります。

[test.js L193–224](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L193-L224) · [readme.md L97–128](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/readme.md#L97-L128) · [index.js L65–96](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L65-L96)

## 実装上の挙動

rejectOnClear が true のとき、clearQueue() はキューが空になるまで dequeue し、各項目の reject を AbortError で呼びます。false の場合は queue.clear() だけを行い、待機中の Promise は未解決のままになります。

[index.js L65–96](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/index.js#L65-L96) · [readme.md L129–160](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/readme.md#L129-L160)

## テストでの確認

テストでは、concurrency 1・rejectOnClear true で1件実行中、2件待機中にします。clearQueue() 前の pendingCount は 2 で、呼び出し後は 0 です。実行中の Promise は正常に完了し、待機していた2件は AbortError で reject されます。なお Node.js 20 では AVA の不具合のため、このテストはスキップされます。

[test.js L193–224](https://github.com/sindresorhus/p-limit/blob/a8a6fbec4e0e866d6d779b10889bb4f5567e70eb/test.js#L193-L224)
