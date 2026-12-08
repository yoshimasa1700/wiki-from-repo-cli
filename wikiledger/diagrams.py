"""Translate cited graph data into a small, predictable subset of Mermaid."""

ARROWS = {
    "flow": "-->",
    "association": "-->",
    "dependency": "..>",
    "inheritance": "--|>",
    "composition": "*--",
    "aggregation": "o--",
}

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["type", "nodes", "edges"],
    "properties": {
        "type": {"enum": ["flowchart", "classDiagram"], "type": "string"},
        "nodes": {"type": "array", "items": {"type": "string"}},
        "edges": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["source", "target", "relation", "label"],
                "properties": {
                    "source": {"type": "string"}, "target": {"type": "string"},
                    "relation": {"type": "string", "enum": list(ARROWS)},
                    "label": {"type": "string"},
                },
            },
        },
    },
}


def _label(value):
    if not isinstance(value, str) or len(value) > 160 or not value.isprintable():
        raise ValueError("図のラベルは160文字以内の1行で指定してください。")
    # Only our renderer emits Mermaid syntax. Quoted labels can also contain
    # Mermaid entities, markup and Markdown strings, so encode metacharacters.
    return "".join(c if c.isalnum() or c in " _.-" else f"#{ord(c)};" for c in value)


def render(graph):
    if not isinstance(graph, dict) or set(graph) != {"type", "nodes", "edges"}:
        raise ValueError("図の形式が不正です。")
    kind, nodes, edges = graph["type"], graph["nodes"], graph["edges"]
    if kind not in ("flowchart", "classDiagram"):
        raise ValueError("図の種類が不正です。")
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= 16:
        raise ValueError("図のノードは1〜16個で指定してください。")
    if not isinstance(edges, list) or not 1 <= len(edges) <= 24:
        raise ValueError("図の関係は1〜24個で指定してください。")
    flow = kind == "flowchart"
    lines = ["flowchart TD" if flow else "classDiagram"]
    ids = {}
    for number, name in enumerate(nodes, start=1):
        label = _label(name)
        if not label.strip() or name in ids:
            raise ValueError("空または重複したノード名があります。")
        ids[name] = f"N{number}"
        prefix = "" if flow else "class "
        lines.append(f'    {prefix}{ids[name]}["{label}"]')
    for edge in edges:
        if not isinstance(edge, dict) or set(edge) != {"source", "target", "relation", "label"}:
            raise ValueError("図の関係の形式が不正です。")
        start, end, relation = edge["source"], edge["target"], edge["relation"]
        if not all(isinstance(v, str) for v in (start, end, relation)) or start not in ids or end not in ids:
            raise ValueError("図が未定義のノードを参照しています。")
        if relation not in ARROWS or flow != (relation == "flow"):
            raise ValueError("図の種類と関係が一致しません。")
        label = _label(edge["label"]) if edge["label"] != "" else ""
        arrow = ARROWS[relation]
        if flow and label:
            arrow += f'|"{label}"|'
        suffix = f" : {label}" if label and not flow else ""
        lines.append(f"    {ids[start]} {arrow} {ids[end]}{suffix}")
    return "\n".join(lines)
