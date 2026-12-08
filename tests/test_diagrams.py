import json
import unittest

from wikiledger import ledger, model


def graph(kind="flowchart", relation="flow", label="次へ"):
    return {"type": kind, "nodes": ["入力", "検出器"],
            "edges": [{"source": "入力", "target": "検出器", "relation": relation, "label": label}]}


def sections(diagram, ids):
    row = {"heading": "概要", "text": "処理の説明。", "citations": ids, "diagram": diagram}
    return model._paragraphs(json.dumps({"paragraphs": [row]}), {"S1"})


class DiagramTests(unittest.TestCase):
    def test_flow_and_class_diagrams_are_fenced_and_cited(self):
        snippets = [{"id": "S1", "path": "sample.py", "start": 2, "end": 4}]
        for data, expected in [(graph(), 'N1 -->|"次へ"| N2'),
                               (graph("classDiagram", "inheritance", ""), "N1 --|> N2")]:
            rows = sections(data, ["S1"])
            page = ledger.render(rows, snippets, [{"path": "sample.py"}], "../", "version")
            self.assertIn('```mermaid\n' + data["type"], page)
            self.assertIn(expected + '\n```\n\n[sample.py L2–4]', page)

    def test_no_evidence_or_no_diagram(self):
        self.assertNotIn("mermaid", sections(graph(), [])[0])
        self.assertNotIn("mermaid", sections(None, ["S1"])[0])

    def test_reject_invalid_references_and_relations(self):
        data = graph()
        data["edges"][0]["target"] = "Unknown"
        for bad in (data, graph("classDiagram"), graph("flowchart", "composition")):
            with self.assertRaises(model.ModelError):
                sections(bad, ["S1"])
        with self.assertRaises(model.ModelError):
            sections(graph(), ["S9"])

    def test_labels_cannot_break_out_of_the_graph(self):
        data = graph()
        label = 'C++ `[\"x\"]` <T>'
        data["nodes"][0] = data["edges"][0]["source"] = label
        mermaid = sections(data, ["S1"])[0]["mermaid"]
        self.assertNotIn(label, mermaid)
        self.assertNotIn("<T>", mermaid)
        self.assertEqual(len(mermaid.splitlines()), 4)
        data["edges"][0]["label"] = "one\n```"
        with self.assertRaises(model.ModelError):
            sections(data, ["S1"])
