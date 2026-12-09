# DiscordでWikiに質問する

Discordで `/wiki` を選び、`input` に次のいずれかを入力します。

```text
ask apriltag 四角形の候補はどのように選びますか？
save apriltag 四角形の候補はどのように選びますか？
```

`ask` は構築済みのWikiを読み、回答と出典を返します。`save` は同じCLIの `ask --save` を実行します。出典のある回答を保存し、新しい説明があれば本文にも反映します。直前の未保存回答をそのまま保存したい場合に、その回答を指定する機能はありません。Wiki名を確認するには引数なしで `/wiki` を実行します。

## OpenClawへの追加

Discordを接続したOpenClawのホストで、このリポジトリのルートから実行します。

```sh
openclaw plugins install ./integrations/openclaw
```

ローカルプラグインの初回導入で確認を求められた場合は、ソースを確認し、同じコマンドに `--force` を付けます。`plugins.entries.wiki-from-repo-discord.config` に次の形式で設定します。

```json
{
  "executable": "/absolute/path/to/wiki-from-repo",
  "backendBinDirs": ["/absolute/path/to/claude/bin"],
  "wikis": {
    "apriltag": "/absolute/path/to/examples/apriltag.json"
  }
}
```

`backendBinDirs` はGatewayのPATHに追加するディレクトリです。WikiごとにCLIで一度 `build` しておきます。質問はOpenClawが認可したDiscord利用者が実行できます。保存は、さらに `commands.ownerAllowFrom` に `discord:ユーザーID` がある人に限ります。Discord上で使用できるコマンドとチャンネルはOpenClawのDiscord設定に従います。
