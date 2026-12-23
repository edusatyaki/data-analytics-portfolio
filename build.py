"""Build notebooks from src/NN.txt.  Cells: '#%% md', '#%% py', '#%% py fig=name'.
{{key:fmt}} in markdown is filled from the metrics dict M that the notebook itself computed."""
import re, sys, json, base64
from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient
R = Path(__file__).resolve().parent
def web_safe(t):
    """Kaggle and GitHub read $...$ as maths, and join **Data:** and **Reader:** lines without a hard break."""
    t = re.sub(r"(?<!\\)\$", r"\\$", t)
    return re.sub(r"(?m)^(\*\*\w+:\*\*.*\S)\n(?=\*\*\w+:\*\*)", r"\1  \n", t)

def build(n):
    f = R / "src" / f"{n}.txt"; txt = f.read_text()
    parts = re.split(r"^#%% (.*)$", txt, flags=re.M)[1:]
    nb = nbf.v4.new_notebook(); figs = {}
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    for head, body in zip(parts[::2], parts[1::2]):
        body = body.strip("\n")
        if body.startswith("SETUP"): body = (R / "src/_setup.py").read_text().strip() + body[5:]
        if head.startswith("md"): nb.cells.append(nbf.v4.new_markdown_cell(body))
        else:
            nb.cells.append(nbf.v4.new_code_cell(body))
            m = re.search(r"fig=(\S+)", head)
            if m: figs[len(nb.cells) - 1] = m[1]
    slug = re.search(r"^SLUG: (.*)$", (R / "src" / f"{n}.meta").read_text(), flags=re.M)[1]
    wd = R / "build" / n; wd.mkdir(parents=True, exist_ok=True)
    nb.cells.append(nbf.v4.new_code_cell('Path("metrics.json").write_text(json.dumps(M, default=float, indent=1));'))
    NotebookClient(nb, timeout=600, resources={"metadata": {"path": str(wd)}}).execute()
    nb.cells.pop()
    M = json.loads((wd / "metrics.json").read_text())
    def sub(m):
        k, _, fm = m[1].partition(":"); return format(M[k], fm)
    for c in nb.cells:
        if c.cell_type == "markdown": c.source = web_safe(re.sub(r"\{\{(.+?)\}\}", sub, c.source))
        else:
            for o in c.outputs:
                if o.output_type == "stream" and o.name == "stderr": print(n, "STDERR", o.text[:300])
    (R / "docs/img").mkdir(parents=True, exist_ok=True)
    for i, name in figs.items():
        for o in nb.cells[i].outputs:
            if "image/png" in o.get("data", {}): (R / f"docs/img/{n}-{name}.png").write_bytes(base64.b64decode(o.data["image/png"]))
    out = R / "notebooks" / f"{slug}.ipynb"; nbf.write(nb, out)
    print(n, "ok", len(nb.cells), "cells", out.stat().st_size // 1024, "KB")
    return nb
def dump(nb):
    for c in nb.cells:
        if c.cell_type == "code":
            for o in c.outputs:
                if o.output_type == "stream": print(o.text.rstrip())
                elif "text/plain" in o.get("data", {}) and "image/png" not in o.data: print(o.data["text/plain"][:2600])
if __name__ == "__main__":
    nb = build(sys.argv[1])
    if "-v" in sys.argv: dump(nb)
