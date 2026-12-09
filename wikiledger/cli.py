"""Command line entry point."""
import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from . import ledger, sources


def init_config(destination, repository, ref, provider):
    destination = destination.expanduser()
    destination = destination.parent.resolve() / destination.name
    if os.path.lexists(destination):
        raise ValueError(f"設定ファイルは既に存在します: {destination}")
    location = repository
    if "://" not in location and not location.startswith("git@"):
        location = os.path.relpath(Path(location).expanduser().resolve(), destination.parent)
    source = {"type": "git", "location": location, "ref": ref}
    with tempfile.TemporaryDirectory() as state:
        snapshot = sources.collect({"source": source}, destination.parent, Path(state))
    source["ref"] = snapshot["revision"]
    source["files"] = {f["role"]: f["path"] for f in snapshot["files"]}
    output_name = snapshot["name"] if destination.stem == "wiki" else destination.stem
    cfg = {"source": source, "output": "./" + output_name + "-wiki",
           "language": "日本語", "model": {"provider": provider}}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        draft = Path(staging) / "wiki.json"
        draft.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.link(draft, destination)  # Publish a complete file without replacing an existing one.
    print(f"{destination}  ({source['ref']})")
    for role in ("readme", "entry", "core", "tests"):
        print(f"  {role}: {source['files'].get(role, '候補なし')}")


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
        if save:
            print(f"Wiki本文: {path.parent.parent / 'overview.md'}", file=sys.stderr)
    elif save:
        print("出典を特定できなかったため、Q&Aへの保存を保留しました。", file=sys.stderr)
    else:
        print("この回答は未保存です。Wikiに残すには ask --save で質問してください。", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="wiki-from-repo", description="原資料から出典付きのMarkdown Wikiを作る")
    parser.add_argument("-c", "--config", type=Path, default=Path("wiki.json"), help="JSON設定ファイル")
    commands = parser.add_subparsers(dest="action", required=True)
    init = commands.add_parser("init", help="リポジトリから原資料を選び、設定ファイルを生成")
    init.add_argument("repository", help="GitHubのHTTPS URLまたはローカルリポジトリ")
    init.add_argument("--ref", default="HEAD", help="対象ブランチ、タグ、コミット")
    init.add_argument("--provider", choices=("codex", "claude"), default="codex")
    build = commands.add_parser("build", help="原資料を取り込み、概要と目次を生成")
    build.add_argument("--refresh", action="store_true", help="同じ版の概要を生成し直す")
    ask = commands.add_parser("ask", help="現行のWikiと原資料に質問（引数省略で対話）")
    ask.add_argument("question", nargs="?")
    ask.add_argument("--save", action="store_true", help="出典付きの回答を保存し、新しい説明を現行版の概要に加える")
    commands.add_parser("lint", help="原資料のハッシュと現行版の目次を点検")
    args = parser.parse_args(argv)
    try:
        if args.action == "init":
            init_config(args.config, args.repository, args.ref, args.provider)
            return 0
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
