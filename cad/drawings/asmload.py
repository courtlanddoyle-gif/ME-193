"""Read the team's full assembly STEP (source_step/full_assembly.step.gz) into a tree of placed shapes.

Node = dict(name, shape (cq.Shape in world mm), children [Node], asm bool).
The parsed tree is cached as BREP files in .asm_cache/ so later runs are fast.
"""
import gzip
import pickle
import resource
import shutil
import tempfile
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
SRC = HERE / "source_step" / "full_assembly.step.gz"
CACHE = HERE / ".asm_cache"


def _read():
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDF import TDF_Label, TDF_LabelSequence
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFDoc import XCAFDoc_DocumentTool
    from OCP.TopLoc import TopLoc_Location

    tmp = Path(tempfile.mkdtemp()) / "asm.step"
    with gzip.open(SRC, "rb") as f, open(tmp, "wb") as g:
        shutil.copyfileobj(f, g)
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    r = STEPCAFControl_Reader()
    r.SetNameMode(True)
    r.ReadFile(str(tmp))
    r.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())

    def name(l):
        n = TDataStd_Name()
        return n.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), n) else "?"

    def walk(lab, loc):
        out = []
        c = TDF_LabelSequence()
        st.GetComponents_s(lab, c)
        for i in range(1, c.Length() + 1):
            comp = c.Value(i)
            l2 = loc.Multiplied(st.GetLocation_s(comp))
            rl = TDF_Label()
            st.GetReferredShape_s(comp, rl)
            node = {"name": name(rl), "asm": st.IsAssembly_s(rl), "children": []}
            if node["asm"]:
                node["children"] = walk(rl, l2)
                node["shape"] = cq.Compound.makeCompound([k["shape"] for k in node["children"]])
            else:
                node["shape"] = cq.Shape.cast(st.GetShape_s(rl).Moved(l2))
            out.append(node)
        return out

    roots = TDF_LabelSequence()
    st.GetFreeShapes(roots)
    return walk(roots.Value(1), TopLoc_Location())


def _flat(nodes, pre=""):
    for i, n in enumerate(nodes):
        key = f"{pre}{i:02d}"
        yield key, n
        yield from _flat(n["children"], key + "_")


def load():
    idx = CACHE / "tree.pkl"
    if idx.exists():
        meta = pickle.load(open(idx, "rb"))

        def build(m):
            n = {"name": m["name"], "asm": m["asm"], "children": [build(c) for c in m["children"]]}
            n["shape"] = (cq.Compound.makeCompound([c["shape"] for c in n["children"]]) if n["asm"]
                          else cq.Shape.importBrep(str(CACHE / (m["key"] + ".brep"))))
            return n
        return [build(m) for m in meta]
    resource.setrlimit(resource.RLIMIT_AS, (12 << 30, 12 << 30))
    tree = _read()
    CACHE.mkdir(exist_ok=True)

    def meta(nodes, pre=""):
        out = []
        for i, n in enumerate(nodes):
            key = f"{pre}{i:02d}"
            if not n["asm"]:
                n["shape"].exportBrep(str(CACHE / (key + ".brep")))
            out.append({"name": n["name"], "asm": n["asm"], "key": key, "children": meta(n["children"], key + "_")})
        return out
    pickle.dump(meta(tree), open(idx, "wb"))
    return tree


def find(nodes, name):
    for n in nodes:
        if n["name"] == name:
            return n
        f = find(n["children"], name)
        if f:
            return f
    return None
