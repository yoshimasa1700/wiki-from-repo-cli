# Repo Docs to Wiki CLI

Gitリポジトリや文書フォルダから、出典付きのMarkdown Wikiを作るCLIです。コードの場合はコミットを一つに固定し、README・起動の入口・主要処理・テストを根拠に「何を入力し、どこを通り、何が出るか」を1ページにまとめます。生成後は端末から質問でき、残したい回答をその版のWikiに追加できます。

[生成したWikiの例](examples/output/pretty-bytes/overview.md) · [質問と回答の例](examples/output/pretty-bytes/qa.md)

## まず試す

macOSまたはLinuxで、Python 3.9以上、Git、ログイン済みのCodex CLIを使います。Pythonの実行時依存パッケージはありません。Codexバックエンドは `codex-cli 0.173.0-alpha.4.1` で動作確認しています。別のモデルを使う場合は下のOpenAI互換API設定を参照してください。

```sh
git clone https://github.com/yoshimasa1700/repo-docs-to-wiki-cli.git
cd repo-docs-to-wiki-cli
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install .
repo-docs-to-wiki -c examples/pretty-bytes.json build
repo-docs-to-wiki -c examples/pretty-bytes.json ask --save "prettyBytes(1337) の戻り値は何ですか？"
repo-docs-to-wiki -c examples/pretty-bytes.json lint
```

`build` が表示する `index.md` をMarkdownビューアで開いてください。入力例は、バイト数を読みやすい文字列に変換する小規模なJavaScriptライブラリ [pretty-bytes v7.2.0](https://github.com/sindresorhus/pretty-bytes/tree/a35ed21bb4169c0bf40942ffa2987a06b8cd2854) です。実装、README、テストへ同じコミットの行リンクをたどれます。[上流のMITライセンス](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/license)

`ask` の質問を省くと対話モードになります。各質問は独立して扱います。`--save` を付けた場合は出典のある回答をファイルに残し、目次にも追加します。`/quit` または Ctrl-D で終了します。

```sh
repo-docs-to-wiki -c examples/pretty-bytes.json ask
```

リポジトリ直下では、インストールを省いて `python3 -m wikiledger` でも同じ操作ができます。以前のコマンド名 `wiki-ledger` も使えます。

## 自分の原資料を指定する

**Gitリポジトリ。** [設定例](examples/pretty-bytes.json)をコピーし、`source.location` にGitHubのHTTPS URLまたは手元のリポジトリのパスを指定します。`ref` にはSHA・タグ・ブランチを指定できます。省略時はビルド時のHEADを解決し、原資料の読み出しから引用まで同じコミットを使います。ローカルの未コミット変更は対象外です。

`source.files` で `readme`、`entry`、`core`、`tests` にファイル名またはファイル名の配列を割り当てられます。省略時はファイル名と配置から候補を選びます。大きなリポジトリでは、実際に読みたい機能の入口・実装・テストを指定すると経路を追いやすくなります。GitHubのoriginを持つローカルリポジトリでは固定コミットへのURLを自動で組み立てます。別のGitHub互換の閲覧URLは `source.web_url` で指定できます。閲覧URLがなければWikiに保存した原資料へリンクします。

**文書のグループ。** [文書用の設定例](examples/documents.json)では `source.type` を `docs`、`source.location` をフォルダにします。Markdown、テキスト、reStructuredText、AsciiDoc、Org等を再帰的に集め、選んだファイル名と内容のハッシュを版として使います。明示指定なら他のUTF-8テキストも扱えます。入力元と出力先は別々のディレクトリにします。相対パスは設定ファイルを基準に解決します。

```sh
repo-docs-to-wiki -c examples/documents.json build
repo-docs-to-wiki -c examples/documents.json ask "撮影距離は何mですか？"
```

## Wikiの更新と質問

[LLM Wikiの原提案](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)を参考に、原資料、LLMが書くWiki、運用ルールを分けています。

| 出力 | 役割 |
| --- | --- |
| `index.md` | 現行版の概要・Q&Aへの入口 |
| `SCHEMA.md` | 編集できる運用ルール。概要生成と質問時にモデルへ渡す |
| `raw/<snapshot>/files/` | 取り込み時の原資料。隣の `manifest.json` にパス・役割・ハッシュ・利用可能な参照URLを記録 |
| `wiki/<snapshot>/overview.md` | 入力から出力までの概要、または文書群の要点と出典 |
| `wiki/<snapshot>/qa/` | その版に対して明示的に保存した質問と回答 |
| `log.md` | 取り込み・Q&A保存の履歴。過去版のページもここから開ける |

- **取り込む。** `build` を再実行すると現在の入力を解決します。原資料と生成設定が同じならモデル呼び出しを省略します。同じ版の概要を明示的に書き直す場合は `build --refresh` を使います。版が変わると新しい概要に切り替え、旧版のWikiとQ&Aを履歴に保存します。
- **質問する。** `ask` は最後にビルドした版を読みます。その版の概要・関連する保存済みQ&Aを手掛かりに、原資料から選んだ抜粋をモデルに渡します。根拠を特定できなければ「未確認」と返し、その回答だけではQ&Aを保存しません。同じ質問を同じ設定ですでに保存していれば再利用します。
- **点検する。** `lint` は現行版の原資料ハッシュ、概要・Q&Aへの目次リンク、生成したソースリンクのパスと行範囲をローカルで検査します。文章の主張が引用内容から言えるかは、リンク先で確認してください。

## モデル設定と規模の目安

既定は `"model": {"provider": "codex"}` です。モデルに送る内容は編集ルール、質問、選んだ原資料の抜粋、必要に応じて生成済みWikiの一部です。社内資料などでは、その内容を扱えるモデルを設定してください。JSON応答に対応するOpenAI互換サーバーの設定例です。

```json
{
  "provider": "openai-compatible",
  "name": "your-model-id",
  "base_url": "http://localhost:8000/v1",
  "api_key_env": "WIKI_MODEL_API_KEY",
  "timeout": 120
}
```

このオブジェクトを設定ファイルの `model` に置きます。リモートAPIではHTTPSと指定した環境変数のキーを使います。ローカルホストではキーを省略できます。

プロトタイプでは語句・コード上の入口・ファイルの役割から、1回につき最大48抜粋・計40,000文字の根拠を選びます。取り込み上限は1ファイル2 MiB、選択した原資料の合計12 MiBです。大きなコードベースでファイル間の呼び出しを網羅する場合や、設計の理由を問う場合は、対象モジュールや設計文書を明示してください。

## 開発

```sh
python3 -m unittest discover -s tests -v
```
