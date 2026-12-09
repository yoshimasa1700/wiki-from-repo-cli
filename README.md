# Wiki from Repo CLI

Gitリポジトリや文書フォルダから、出典付きのMarkdown Wikiを作るCLIです。コードの場合はコミットを一つに固定し、README・起動の入口・主要処理・テストを根拠に「何を入力し、どこを通り、何が出るか」を1ページにまとめます。生成後は端末から質問でき、残したい回答をその版のWikiに追加できます。

[生成したWikiの例](examples/output/pretty-bytes/overview.md) · [質問と回答の例](examples/output/pretty-bytes/qa.md) · [Discordから質問・保存する](integrations/openclaw/README.md)

## まず試す

macOSまたはLinuxで、Python 3.9以上とGitを使います。以下の `pretty-bytes` 例はログイン済みのCodex CLIを使います。Claudeを使う場合は同じ手順でCLIをインストールし、[Claudeのサンプル](#claude-samples)へ進んでください。Pythonの実行時依存パッケージはありません。

```sh
git clone https://github.com/yoshimasa1700/wiki-from-repo-cli.git
cd wiki-from-repo-cli
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install .
```

Codexを使う場合の実行例です。

```sh
wiki-from-repo -c examples/pretty-bytes.json build
wiki-from-repo -c examples/pretty-bytes.json ask --save "prettyBytes(1337) の戻り値は何ですか？"
wiki-from-repo -c examples/pretty-bytes.json lint
```

`build` が表示する `index.md` をMarkdownビューアで開いてください。入力例は、バイト数を読みやすい文字列に変換する小規模なJavaScriptライブラリ [pretty-bytes v7.2.0](https://github.com/sindresorhus/pretty-bytes/tree/a35ed21bb4169c0bf40942ffa2987a06b8cd2854) です。実装、README、テストへ同じコミットの行リンクをたどれます。[上流のMITライセンス](https://github.com/sindresorhus/pretty-bytes/blob/a35ed21bb4169c0bf40942ffa2987a06b8cd2854/license)

`ask` の質問を省くと対話モードになります。各質問は独立して扱います。`--save` を付けた場合は出典のある回答をファイルに残し、目次と現行版の概要末尾の「この版のQ&A」から開けます。保存時にはモデルが回答と現在の概要を読み、原資料で裏付けられる新しい説明を本文の該当節に加えます。概要に十分な説明があれば本文の追記は省きます。対話は `/quit` または Ctrl-D で終了します。

```sh
wiki-from-repo -c examples/pretty-bytes.json ask
```

リポジトリ直下では、インストールを省いて `python3 -m wikiledger` でも同じ操作ができます。旧コマンドの `repo-docs-to-wiki` と `wiki-ledger` も互換用に使えます。

<a id="claude-samples"></a>
## Claudeで小規模なOSSを試す

3件の設定はClaude Codeの `sonnet` を指定しています。Claude CodeをまだインストールしていないMacでは `brew install --cask claude-code` を実行します。リポジトリ直下で仮想環境を有効にし、初回は `claude auth login`、ログイン済みなら `claude auth status` で確認してください。既存のチェックアウトを更新した場合は、`git pull --ff-only` の後に `python3 -m pip install .` をもう一度実行すると、新しいバックエンドが使えます。以下の3件はClaude Code 2.1.325で動作確認しています。[Claude Codeのセットアップ](https://code.claude.com/docs/en/setup) · [ログインと利用できるアカウント](https://code.claude.com/docs/en/authentication)

| サンプル | 試せること | 設定と生成済みWiki |
| --- | --- | --- |
| escape-string-regexp（JavaScript） | 11行の実装で特殊文字の変換を追う | [設定](examples/escape-string-regexp.json) · [概要](examples/output/escape-string-regexp/overview.md) · [回答](examples/output/escape-string-regexp/qa.md) |
| roman（Python） | CLIの入口から整数をローマ数字に変換する関数までたどる | [設定](examples/roman.json) · [概要](examples/output/roman/overview.md) · [回答](examples/output/roman/qa.md) |
| p-limit（JavaScript） | 非同期処理の実行中と待機中で挙動がどう変わるか確かめる | [設定](examples/p-limit.json) · [概要](examples/output/p-limit/overview.md) · [回答](examples/output/p-limit/qa.md) |

表の「概要」は前回Codexで生成したMarkdown、「回答」は今回同じコミットの原資料からClaude Sonnetで生成したQ&Aです。以下の `build` はClaudeで概要を生成し、`examples/<サンプル名>-wiki/index.md` から読めます。`ask --save` は根拠のある回答をそのWikiに保存します。

```sh
wiki-from-repo -c examples/escape-string-regexp.json build
wiki-from-repo -c examples/escape-string-regexp.json ask --save 'foo - bar のハイフンは、実際の返り値では何文字になりますか？ その文字を順に教えてください。'

wiki-from-repo -c examples/roman.json build
wiki-from-repo -c examples/roman.json ask --save 'roman コマンドで整数 4 を渡すと、どの関数を通って何が出力されますか？'

wiki-from-repo -c examples/p-limit.json build
wiki-from-repo -c examples/p-limit.json ask --save 'concurrency: 1、rejectOnClear: true で1件実行中・2件待機中に clearQueue() を呼ぶと、それぞれどうなりますか？'
```

## URLだけで設定を作る

`wiki-from-repo init https://github.com/OWNER/REPO` は、リポジトリの現在のHEADをコミットSHAに固定し、README・入口・主要処理・テストの候補を抽出して `wiki.json` に書き出します。モデル呼び出しは不要です。生成されたファイルを編集してから `wiki-from-repo build` を実行できます。

AprilTagの例です。タグとClaudeの指定は任意です。既存の設定ファイルは上書きしません。

```sh
wiki-from-repo -c apriltag-auto.json init https://github.com/AprilRobotics/apriltag --ref v3.4.5 --provider claude
wiki-from-repo -c apriltag-auto.json build
```

[生成済みの設定例](examples/apriltag-auto.json)。名前・ディレクトリ構成のほか、対応するNode.jsやPythonのパッケージでは宣言された入口も手掛かりにします。ライブラリでは利用例を入口として選ぶことがあります。各役割につき最大1件を提案し、候補がない役割は端末に「候補なし」と表示します。特定機能に絞りたい場合や出典を追加したい場合は `source.files` を編集できます。

## 自分の原資料を指定する

**Gitリポジトリ。** [設定例](examples/pretty-bytes.json)をコピーし、`source.location` にGitHubのHTTPS URLまたは手元のリポジトリのパスを指定します。`ref` にはSHA・タグ・ブランチを指定できます。省略時はビルド時のHEADを解決し、原資料の読み出しから引用まで同じコミットを使います。ローカルの未コミット変更は対象外です。

`source.files` で `readme`、`entry`、`core`、`tests` にファイル名またはファイル名の配列を割り当てられます。省略時はファイル名と配置から候補を選びます。大きなリポジトリでは、実際に読みたい機能の入口・実装・テストを指定すると経路を追いやすくなります。GitHubのoriginを持つローカルリポジトリでは固定コミットへのURLを自動で組み立てます。別のGitHub互換の閲覧URLは `source.web_url` で指定できます。閲覧URLがなければWikiに保存した原資料へリンクします。

**文書のグループ。** [文書用の設定例](examples/documents.json)では `source.type` を `docs`、`source.location` をフォルダにします。Markdown、テキスト、reStructuredText、AsciiDoc、Org等を再帰的に集め、選んだファイル名と内容のハッシュを版として使います。明示指定なら他のUTF-8テキストも扱えます。入力元と出力先は別々のディレクトリにします。相対パスは設定ファイルを基準に解決します。

```sh
wiki-from-repo -c examples/documents.json build
wiki-from-repo -c examples/documents.json ask "撮影距離は何mですか？"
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
- **質問する。** `ask` は最後にビルドした版を読みます。その版の概要・関連する保存済みQ&Aを手掛かりに、原資料から選んだ抜粋をモデルに渡します。根拠を特定できなければ「未確認」と返し、その回答だけではQ&Aを保存しません。同じ設定の保存済み回答は再利用します。旧バージョンで保存した質問も、同じ文面で `ask --save` を実行すれば本文への反映を試せます。同じ版の `build --refresh` では保存した加筆を再適用します。
- **点検する。** `lint` は現行版の原資料ハッシュ、概要・Q&Aへの目次リンク、生成したソースリンクのパスと行範囲をローカルで検査します。文章の主張が引用内容から言えるかは、リンク先で確認してください。

## Mermaidで処理や型の関係を読む

[内部アルゴリズムの質問を反映したAprilTagの概要](examples/output/apriltag/overview.md#主要な処理と調整) · [AprilTag v3.4.5のフローチャートとクラス図](examples/output/apriltag/diagrams.md)

概要（`build`）と質問への回答（`ask`）は、処理順・分岐を説明するときにはフローチャート、クラスや構造体の関係を説明するときにはクラス図をMarkdownに埋め込みます。図の下の出典リンクで、矢印の意味を原資料と照合できます。単純な値など、文章だけで十分な質問には図を省きます。

```sh
wiki-from-repo -c examples/p-limit.json build
wiki-from-repo -c examples/p-limit.json ask --save 'タスクの受付から実行・完了までをフローチャートで示してください。'
```

GitHubやMermaid対応のMarkdownプレビューでファイルを開くと図が表示されます。端末ではそのまま `mermaid` コードブロックを読めます。Wikiを生成する側にNode.jsやMermaid CLIを追加する必要はありません。[GitHubでの図の表示](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams)

## モデル設定と規模の目安

既定は `"model": {"provider": "codex"}` です。Claude Codeを使う場合は設定ファイルに `"model": {"provider": "claude", "name": "sonnet", "timeout": 180}` を指定します。モデルに送る内容は編集ルール、質問、選んだ原資料の抜粋、必要に応じて生成済みWikiの一部です。社内資料などでは、その内容を扱えるモデルを設定してください。JSON応答に対応するOpenAI互換サーバーの設定例です。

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
