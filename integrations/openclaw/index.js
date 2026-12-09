import { execFile } from "node:child_process";
import { delimiter, isAbsolute } from "node:path";
import { promisify } from "node:util";

const runFile = promisify(execFile);
const usage = "/wiki ask <Wiki名> <質問>\n/wiki save <Wiki名> <質問>";

export default {
  id: "wiki-from-repo-discord",
  register(api) {
    const busy = new Set();
    const settings = api.pluginConfig ?? {};
    api.registerCommand({
      name: "wiki",
      description: "登録済みWikiに質問する、または回答を保存して本文に反映する",
      channels: ["discord"],
      acceptsArgs: true,
      requireAuth: true,
      async handler(ctx) {
        if (ctx.channel !== "discord" || !ctx.isAuthorizedSender) {
          return { text: "このコマンドの利用権限がありません。" };
        }
        const wikis = settings.wikis ?? {};
        const match = /^(ask|save)\s+(\S+)\s+([\s\S]+)$/u.exec((ctx.args ?? "").trim());
        if (!match || !Object.hasOwn(wikis, match[2])) {
          return { text: usage + "\n利用できるWiki: " + Object.keys(wikis).sort().join(", ") };
        }
        const [, action, alias, question] = match;
        if (action === "save") {
          // External plugins do not receive the bundled-only owner capability.
          // Match the Discord-authenticated sender against an explicit Discord owner.
          const owners = ctx.config.commands?.ownerAllowFrom ?? [];
          if (!/^\d+$/.test(ctx.senderId ?? "") || !owners.includes("discord:" + ctx.senderId)) {
            return { text: "Wikiに保存できるのはDiscordの所有者だけです。" };
          }
        }
        if ([...question].length > 4000) return { text: "質問は4000文字以内で入力してください。" };
        const config = wikis[alias];
        if (!isAbsolute(config) || !isAbsolute(settings.executable ?? "")) {
          return { text: "Wiki設定と実行コマンドの絶対パスを確認してください。" };
        }
        if (busy.has(config)) return { text: "このWikiは処理中です。終了後にもう一度実行してください。" };
        busy.add(config);
        try {
          const args = ["-c", config, "ask"];
          if (action === "save") args.push("--save");
          args.push("--", question);
          const { stdout, stderr } = await runFile(settings.executable, args, {
            env: { ...process.env, PATH: [...(settings.backendBinDirs ?? []), process.env.PATH].filter(Boolean).join(delimiter) },
            timeout: 600_000,
            maxBuffer: 4 * 1024 * 1024,
          });
          // Local file links cannot be opened on another Discord device. Keep their source labels.
          const answer = stdout.trim().replace(/\]\(file:\/\/[^)\n]*\)/g, "]");
          if (action === "ask") return { text: answer };
          const status = /^Q&A: /m.test(stderr) ? "Q&Aを保存済みです。" : "出典を特定できず、保存を保留しました。";
          return { text: status + "\n\n" + answer };
        } catch (error) {
          api.logger.warn("Wiki command failed: " + action + " (" + (error.code ?? error.signal ?? "unknown") + ")");
          return { text: "Wikiの処理を完了できませんでした。設定したCLIで同じ質問を実行し、Wikiとバックエンドの状態を確認してください。" };
        } finally {
          busy.delete(config);
        }
      },
    });
  },
};
