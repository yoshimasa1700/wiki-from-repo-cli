"""Command line entry point."""
import argparse
import json
import re
import sys
from pathlib import Path

from . import ledger


def load_config(path):
    path = path.expanduser().resolve()
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or not isinstance(cfg.get("source"), dict):
        raise ValueError("JSON設定ファイルに source を指定してください。")
    source = cfg["source"]
    if source.get("type") not in ("git", "docs") or not isinstance(source.get("location"), str) or not source["location"].strip():
        raise ValueError("source.type (git/docs) と source.location が必要です。")
    if not isinstance(cfg.get("model", {}), dict):
        raise ValueError("model には provider などを含むオブジェクトを指定してください。")
    output = cfg.get("output", "./wiki-output")
    if not isinstance(output, str) or not output.strip():
        raise ValueError("output に出力先のディレクトリを指定してください。")
    root = (path.parent / Path(output).expanduser()).resolve()
    if source["type"] == "docs":
        docs = (path.parent / Path(source["location"]).expanduser()).resolve()
        if root.is_relative_to(docs) or docs.is_relative_to(root):
            raise ValueError("文書の入力元とWikiの出力先には別々のディレクトリを指定してください。")
    return cfg, path.parent, root


def show_answer(config, base, root, question, save):
    answer, path = ledger.ask(config, base, root, question, save)
    # A terminal response has no Markdown file to resolve relative links against.
    answer = re.sub(r"(?m)^<!-- wiki-ledger-settings: [a-f0-9]{64} -->\n", "", answer)
    print(answer.replace("](../../../raw/", "](" + root.as_uri() + "/raw/"))
    if path:
        print(f"Q&A: {path}", file=sys.stderr)
    elif save:
        print("出典を特定できなかったため、Q&Aへの保存を保留しました。", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="repo-docs-to-wiki", description="原資料から出典付きのMarkdown Wikiを作る")
    parser.add_argument("-c", "--config", type=Path, default=Path("wiki.json"), help="JSON設定ファイル")
    commands = parser.add_subparsers(dest="action", required=True)
    build = commands.add_parser("build", help="原資料を取り込み、概要と目次を生成")
    build.add_argument("--refresh", action="store_true", help="同じ版の概要を生成し直す")
    ask = commands.add_parser("ask", help="現行のWikiと原資料に質問（引数省略で対話）")
    ask.add_argument("question", nargs="?")
    ask.add_argument("--save", action="store_true", help="根拠のある回答を現行版のQ&Aに保存")
    commands.add_parser("lint", help="原資料のハッシュと現行版の目次を点検")
    args = parser.parse_args(argv)
    try:
        config, base, root = load_config(args.config)
        if args.action == "build":
            overview = ledger.build(config, base, root, args.refresh)
            print(f"{root / 'index.md'}\n{overview}")
        elif args.action == "lint":
            print(ledger.lint(config, base, root))
        elif args.question is not None:
            show_answer(config, base, root, args.question, args.save)
        else:
            with ledger.locked(root):
                ledger.active_data(root, config, base)
            print("質問を入力してください。/quit で終了します。", file=sys.stderr)
            while True:
                try:
                    question = input("wiki> ").strip()
                except EOFError:
                    break
                if question == "/quit":
                    break
                if question:
                    show_answer(config, base, root, question, args.save)
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"{parser.prog}: {exc}", file=sys.stderr)
        return 1
    return 0
