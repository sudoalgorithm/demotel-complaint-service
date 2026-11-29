#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Function-level dependency map for a compiled Java project.

Reads the compiled classes with `javap` (part of the JDK), so the map is exact: every edge is a call that is
really in the bytecode. Nothing is sent anywhere. Writes one self-contained HTML file you open in a browser.

    ./mvnw -q compile
    python3 callgraph.py                       # or: uv run callgraph.py
    python3 callgraph.py --json target/callgraph.json   # also write JSON for an AI assistant
    open target/callgraph.html                 # Windows: start target\\callgraph.html

Options: --classes DIR (default target/classes), --out FILE, --package PREFIX (default: detected).
Click a function to see its parameters, return type, the fields it reads and writes, the constants and log
messages it uses, its annotations, what it calls and who calls it.
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIP_METHODS = {"values", "valueOf", "$values", "<clinit>", "toString", "hashCode", "equals"}


def short(t):
    """com.demotel.complaints.complaint.Complaint -> Complaint; keeps generics readable."""
    return re.sub(r"\b(?:[a-z_][\w]*\.)+([A-Z][\w$]*)", r"\1", t)


def internal_to_dotted(s):
    return s.replace("/", ".")


def run_javap(classes_dir, class_names):
    javap = shutil.which("javap")
    if not javap:
        sys.exit("javap not found: install a JDK (Java 17+) and make sure it is on PATH.")
    out = []
    for i in range(0, len(class_names), 40):  # keep the command line short on Windows
        chunk = class_names[i:i + 40]
        r = subprocess.run([javap, "-p", "-v", "-cp", str(classes_dir), *chunk],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            sys.exit(r.stderr)
        out.append(r.stdout)
    return "\n".join(out)


HEADER = re.compile(r"^(?:public |protected |private |final |abstract |sealed |non-sealed |static )*"
                    r"(class|interface|enum|record) ([\w.$]+)(.*?)\s*\{?$")
METHOD = re.compile(r"^  (?:[\w<>\[\],.? $]+ )?([\w$<>]+)\(([^)]*)\)(?: throws [\w., ]+)?;$")
FIELD = re.compile(r"^  ((?:public |protected |private |static |final |volatile |transient )*)([\w<>\[\],.? $]+) ([\w$]+);$")
CALL = re.compile(r"// (?:Interface)?Method (?:([\w/$]+)\.)?([\w$<>\"]+):\(([^)]*)\)(\S+)")
FIELDREF = re.compile(r"(getfield|putfield|getstatic|putstatic)\s+#\d+\s+// Field (?:([\w/$]+)\.)?([\w$]+):")
LDC = re.compile(r"ldc(?:_w)?\s+#\d+\s+// (String|int|long|float|double) (.*)$")
INDY = re.compile(r"invokedynamic\s+#\d+,\s+0\s+// InvokeDynamic #(\d+):")
BSM_REF = re.compile(r"#\d+ REF_\w+ ([\w/$]+)\.([\w$<>]+):\(([^)]*)\)")


def parse(text, prefix):
    classes = {}
    blocks = re.split(r"\n(?=Classfile )", text)
    for block in blocks:
        lines = block.splitlines()
        cls = None
        for i, ln in enumerate(lines):
            m = HEADER.match(ln)
            if m and not ln.startswith(" "):
                cls = {"kind": m.group(1), "name": m.group(2), "rest": m.group(3), "fields": [], "methods": [],
                       "annotations": [], "bsm": {}, "source": ""}
                start = next(j for j in range(i, len(lines)) if lines[j] == "{")
                break
        if not cls or not cls["name"].startswith(prefix):
            continue
        impl = re.search(r"implements ([\w.$<>, ]+)", cls["rest"])
        ext = re.search(r"extends ([\w.$<>]+)", cls["rest"])
        if "extends java.lang.Record" in cls["rest"]:
            cls["kind"] = "record"
        cls["implements"] = [x.strip() for x in impl.group(1).split(",")] if impl else []
        cls["extends"] = ext.group(1) if ext and cls["kind"] != "enum" and cls["kind"] != "record" else None
        if cls["extends"] in ("java.lang.Record", "java.lang.Enum"):
            cls["extends"] = None
        # bootstrap methods (lambdas and method references)
        bsm_idx = None
        for j, ln in enumerate(lines):
            if ln.startswith("BootstrapMethods:"):
                bsm_idx = j
            if ln.startswith("SourceFile:"):
                cls["source"] = ln.split('"')[1]
        if bsm_idx is not None:
            cur = None
            for ln in lines[bsm_idx + 1:]:
                m = re.match(r"^  (\d+): ", ln)
                if m:
                    cur = int(m.group(1))
                    cls["bsm"][cur] = []
                    continue
                if not ln.startswith(" "):
                    break
                r = BSM_REF.search(ln)
                if r and cur is not None and "LambdaMetafactory" not in ln and "ObjectMethods" not in ln:
                    cls["bsm"][cur].append((internal_to_dotted(r.group(1)), r.group(2)))
        # class annotations (lines right after SourceFile)
        in_ann = False
        for ln in lines:
            if ln.startswith("RuntimeVisibleAnnotations:"):
                in_ann = True
                continue
            if in_ann:
                if not ln.startswith(" "):
                    in_ann = False
                    continue
                s = ln.strip()
                if re.match(r"^[a-z][\w.]*\.[A-Z]\w*", s):
                    cls["annotations"].append("@" + short(s.rstrip("(")))
        # members
        body = lines[start + 1:]
        k = 0
        while k < len(body):
            ln = body[k]
            if ln == "}":
                break
            fm = FIELD.match(ln)
            mm = METHOD.match(ln) if not fm else None
            if fm and "(" not in ln:
                cls["fields"].append({"name": fm.group(3), "type": short(fm.group(2)), "mods": fm.group(1).strip()})
                k += 1
                continue
            if mm:
                header = ln.strip().rstrip(";")
                name = mm.group(1)
                if name == cls["name"]:
                    name = "<init>"
                meth = {"name": name, "header": short(header), "params": [], "calls": [], "fields_read": [],
                        "fields_written": [], "constants": [], "annotations": [], "indy": [], "line": None,
                        "param_types": [short(p.strip()) for p in mm.group(2).split(",") if p.strip()],
                        "flags": ""}
                k += 1
                locals_, mparams, section = [], [], None
                while k < len(body) and (body[k].startswith("    ") or body[k] == ""):
                    s = body[k]
                    st = s.strip()
                    if st.startswith("flags:"):
                        meth["flags"] = st
                    if re.match(r"^\s{4,6}[A-Z]\w*:$", s):
                        section = st[:-1]
                    elif st.startswith("Signature:") or st.startswith("descriptor:") or st.startswith("flags:"):
                        section = None
                    c = CALL.search(s)
                    if c and section in (None, "Code"):
                        owner = internal_to_dotted(c.group(1)) if c.group(1) else cls["name"]
                        meth["calls"].append((owner, c.group(2).strip('"'), c.group(3)))
                    f = FIELDREF.search(s)
                    if f:
                        owner = internal_to_dotted(f.group(2)) if f.group(2) else cls["name"]
                        key = "fields_written" if f.group(1).startswith("put") else "fields_read"
                        label = f.group(3) if owner == cls["name"] else f"{short(owner)}.{f.group(3)}"
                        if label not in meth[key]:
                            meth[key].append(label)
                    lc = LDC.search(s)
                    if lc:
                        val = lc.group(2)
                        v = f'"{val}"' if lc.group(1) == "String" else val
                        if v not in meth["constants"]:
                            meth["constants"].append(v)
                    iy = INDY.search(s)
                    if iy:
                        meth["indy"].append(int(iy.group(1)))
                    if section == "LineNumberTable" and meth["line"] is None:
                        lm = re.match(r"line (\d+):", st)
                        if lm:
                            meth["line"] = int(lm.group(1))
                    if section == "LocalVariableTable":
                        lv = re.match(r"^\d+\s+\d+\s+(\d+)\s+(\S+)\s+(\S+)$", st)
                        if lv:
                            locals_.append((int(lv.group(1)), lv.group(2)))
                    if section == "MethodParameters" and st and not st.endswith(":") and not st.startswith("Name "):
                        mparams.append(st.split()[0])
                    if section == "RuntimeVisibleAnnotations":
                        am = re.match(r"^([a-z][\w.]*\.[A-Z]\w*)\($", st) or re.match(r"^([a-z][\w.]*\.[A-Z]\w*)$", st)
                        if am:
                            meth["annotations"].append("@" + short(am.group(1)))
                        # value=["/v1/x"] or value=[class Lcom/x/Foo;] -> readable text
                        clean = re.sub(r"class L([\w/$]+);", lambda x: short(internal_to_dotted(x.group(1))) + ".class", st)
                        vm = re.match(r'^(\w+)=\["?(.*?)"?\]$', clean)
                        if vm and meth["annotations"]:
                            meth["annotations"][-1] += f'("{vm.group(2)}")' if vm.group(1) == "value" else f"({vm.group(1)}={vm.group(2)})"
                    k += 1
                names = mparams or [n for slot, n in sorted(set(locals_)) if n != "this"][: len(meth["param_types"])]
                meth["params"] = [f"{n}: {t}" for n, t in zip(names, meth["param_types"])] or meth["param_types"]
                cls["methods"].append(meth)
                continue
            k += 1
        classes[cls["name"]] = cls
    return classes


def build_graph(classes, prefix):
    nodes, edges, mid = [], [], {}
    pkg_colors = {}
    palette = ["#002060", "#F37021", "#2F5597", "#2E7D32", "#7B1FA2", "#00838F", "#AD1457"]

    def pkg_of(name):
        return ".".join(name.split(".")[:-1])

    def is_accessor(cls, m):
        return cls["kind"] == "record" and not m["param_types"] and any(f["name"] == m["name"] for f in cls["fields"])

    for cname, cls in classes.items():
        if cls["kind"] == "enum":
            continue
        pkg = pkg_of(cname)
        pkg_colors.setdefault(pkg, palette[len(pkg_colors) % len(palette)])
        nodes.append({"data": {"id": cname, "label": short(cname), "kind": "class", "ckind": cls["kind"],
                               "color": pkg_colors[pkg], "pkg": pkg[len(prefix):].lstrip(".") or "(root)",
                               "fields": [f"{f['name']}: {f['type']}" for f in cls["fields"] if "static" not in f["mods"]],
                               "annotations": cls["annotations"], "source": cls["source"],
                               "implements": [short(i) for i in cls["implements"]]}})
        for m in cls["methods"]:
            if m["name"] in SKIP_METHODS or m["name"].startswith("lambda$") or is_accessor(cls, m):
                continue
            if m["name"] == "<init>" and not m["calls"] and not m["fields_written"]:
                continue
            nid = f"{cname}#{m['name']}({','.join(m['param_types'])})"
            mid.setdefault((cname, m["name"]), []).append(nid)
            label = ("new " + short(cname)) if m["name"] == "<init>" else m["name"] + "()"
            nodes.append({"data": {"id": nid, "parent": cname, "label": label, "kind": "method",
                                   "color": pkg_colors[pkg], "cls": short(cname), "header": m["header"],
                                   "params": m["params"], "returns": returns_of(m), "annotations": m["annotations"],
                                   "fields_read": m["fields_read"], "fields_written": m["fields_written"],
                                   "constants": m["constants"], "external": [], "source": cls["source"],
                                   "line": m["line"], "logs": False, "endpoint": next(
                                       (a for a in m["annotations"] if re.match(r"@(Get|Post|Put|Delete|Patch|Request)Mapping", a)), "")}})

    parents = {n["data"].get("parent") for n in nodes if n["data"]["kind"] == "method"}
    nodes[:] = [n for n in nodes if n["data"]["kind"] == "method" or n["data"]["id"] in parents]
    node_by_id = {n["data"]["id"]: n for n in nodes}

    def resolve(owner, name):
        ids = mid.get((owner, name))
        if ids:
            return ids
        cls = classes.get(owner)  # inherited from a superclass in the project
        while cls and cls.get("extends") in classes:
            owner = cls["extends"]
            ids = mid.get((owner, name))
            if ids:
                return ids
            cls = classes.get(owner)
        return []

    def method_targets(cls, m):
        """Calls made by m, including calls made inside its lambdas and method references."""
        calls = list(m["calls"])
        for b in m["indy"]:
            for owner, name in cls["bsm"].get(b, []):
                if name.startswith("lambda$"):
                    lam = next((x for x in cls["methods"] if x["name"] == name), None)
                    if lam:
                        calls += lam["calls"]
                        for key in ("fields_read", "constants"):
                            m[key] += [v for v in lam[key] if v not in m[key]]
                else:
                    calls.append((owner, name, ""))
        return calls

    seen = set()
    for cname, cls in classes.items():
        for m in cls["methods"]:
            if m["name"].startswith("lambda$") or (cname, m["name"]) not in mid:
                continue
            for src in mid[(cname, m["name"])]:
                if not src.endswith(f"({','.join(m['param_types'])})"):
                    continue
                d = node_by_id[src]["data"]
                for owner, name, desc in method_targets(cls, m):
                    if owner.startswith(prefix):
                        if owner == cname and name == "<init>":
                            continue
                        for tgt in resolve(owner, name):
                            if tgt != src and (src, tgt) not in seen:
                                seen.add((src, tgt))
                                edges.append({"data": {"id": f"e{len(edges)}", "source": src, "target": tgt, "kind": "call"}})
                    else:
                        if name == "<init>" and owner in ("java.lang.Object", "java.lang.Record", "java.lang.Enum"):
                            continue
                        ext = f"{short(owner)}.{name}"
                        if ext not in d["external"]:
                            d["external"].append(ext)
                        if owner == "org.slf4j.Logger":
                            d["logs"] = True
                d["fields_read"], d["constants"] = m["fields_read"], m["constants"]

    # interface method -> implementation (dashed)
    for cname, cls in classes.items():
        for iface in cls["implements"]:
            if iface not in classes:
                continue
            for (owner, name), ids in list(mid.items()):
                if owner == iface and (cname, name) in mid:
                    for a in ids:
                        for b in mid[(cname, name)]:
                            edges.append({"data": {"id": f"e{len(edges)}", "source": a, "target": b, "kind": "impl"}})
    for n in nodes:  # callers
        n["data"]["called_by"] = []
    for e in edges:
        if e["data"]["kind"] == "call":
            node_by_id[e["data"]["target"]]["data"]["called_by"].append(node_by_id[e["data"]["source"]]["data"]["cls"]
                                                                     + "." + node_by_id[e["data"]["source"]]["data"]["label"])
            node_by_id[e["data"]["source"]]["data"].setdefault("calls", []).append(
                node_by_id[e["data"]["target"]]["data"]["cls"] + "." + node_by_id[e["data"]["target"]]["data"]["label"])
    return nodes, edges, pkg_colors


def returns_of(m):
    h = m["header"]
    before = h.split(m["name"] + "(")[0] if m["name"] != "<init>" else ""
    parts = before.replace("public ", "").replace("private ", "").replace("protected ", "").replace(
        "static ", "").replace("final ", "").replace("abstract ", "").replace("default ", "").strip()
    return parts or ("(constructor)" if m["name"] == "<init>" else "void")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--classes", default="target/classes")
    ap.add_argument("--out", default="target/callgraph.html")
    ap.add_argument("--package", default=None, help="only classes under this package (default: detected)")
    ap.add_argument("--json", default=None, help="also write the graph as JSON (for an AI assistant to read)")
    a = ap.parse_args()
    cdir = Path(a.classes)
    files = sorted(p for p in cdir.rglob("*.class") if "$" not in p.name or not p.name.split("$")[-1][:1].isdigit())
    if not files:
        sys.exit(f"No .class files in {cdir}. Compile first: ./mvnw -q compile")
    names = [str(p.relative_to(cdir).with_suffix("")).replace("\\", "/").replace("/", ".") for p in files]
    prefix = a.package
    if not prefix:
        common = []
        for seg in zip(*[n.split(".")[:-1] for n in names]):
            if len(set(seg)) != 1:
                break
            common.append(seg[0])
        prefix = ".".join(common)
    classes = parse(run_javap(cdir, names), prefix)
    nodes, edges, colors = build_graph(classes, prefix)
    vendor = "\n".join((HERE / "vendor" / f).read_text(encoding="utf-8")
                       for f in ("cytoscape.min.js", "dagre.min.js", "cytoscape-dagre.min.js"))
    page = TEMPLATE.replace("/*VENDOR*/", vendor).replace("/*DATA*/", json.dumps(
        {"nodes": nodes, "edges": edges, "packages": {k[len(prefix):].lstrip(".") or "(root)": v for k, v in colors.items()},
         "title": prefix}, ensure_ascii=False)).replace("{{TITLE}}", html.escape(prefix))
    if a.json:
        jp = Path(a.json)
        jp.parent.mkdir(parents=True, exist_ok=True)
        funcs = []
        for n in nodes:
            d = n["data"]
            if d["kind"] != "method":
                continue
            funcs.append({k: d.get(k) for k in ("cls", "label", "header", "source", "line", "annotations", "params",
                                                  "returns", "fields_read", "fields_written", "constants", "calls",
                                                  "called_by", "external", "logs", "endpoint")})
        jp.write_text(json.dumps({"package": prefix, "functions": funcs,
                                  "implements": [{"interface": e["data"]["source"], "implementation": e["data"]["target"]}
                                                 for e in edges if e["data"]["kind"] == "impl"]},
                                 ensure_ascii=False, indent=1), encoding="utf-8")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    n_m = sum(1 for n in nodes if n["data"]["kind"] == "method")
    n_c = sum(1 for e in edges if e["data"]["kind"] == "call")
    print(f"{len(classes)} classes, {n_m} functions, {n_c} calls -> {out}")


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dependency map</title>
<style>
:root{--bg:#f6f7fa;--panel:#fff;--ink:#1d2433;--muted:#5a6475;--line:#d9dee7;--navy:#002060;--orange:#F37021}
@media (prefers-color-scheme:dark){:root{--bg:#12151c;--panel:#1b1f29;--ink:#e6e9ef;--muted:#9aa3b2;--line:#2d3342}}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--bg);color:var(--ink)}
header{display:flex;gap:12px;align-items:center;padding:10px 16px;border-bottom:1px solid var(--line);background:var(--panel);flex-wrap:wrap}
header h1{font-size:16px;margin:0 8px 0 0}header input{padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink);min-width:200px}
header button{padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink);cursor:pointer}
.legend{display:flex;gap:10px;flex-wrap:wrap;font-size:12px;color:var(--muted)}.legend span{display:inline-flex;align-items:center;gap:4px}
.legend i{width:10px;height:10px;border-radius:2px;display:inline-block}
main{display:grid;grid-template-columns:1fr 380px;height:calc(100vh - 52px)}#cy{width:100%;height:100%}
aside{border-left:1px solid var(--line);background:var(--panel);overflow:auto;padding:16px}
aside h2{font-size:17px;margin:0 0 2px}aside .sub{color:var(--muted);font-size:12px;margin-bottom:12px;word-break:break-all}
aside h3{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--orange);margin:14px 0 4px}
aside ul{margin:0;padding-left:18px}aside li{margin:2px 0}code,.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12.5px}
.badge{display:inline-block;font-size:11px;padding:1px 6px;border-radius:10px;background:var(--orange);color:#fff;margin-left:6px}
.hint{color:var(--muted)}@media (max-width:800px){main{grid-template-columns:1fr;grid-template-rows:60vh auto}aside{border-left:0;border-top:1px solid var(--line)}}
</style></head><body>
<header><h1>Dependency map · <span class="mono">{{TITLE}}</span></h1>
<input id="q" placeholder="Find a function or class…"><button id="fit">Fit</button><button id="reset">Show all</button>
<div class="legend" id="legend"></div>
<div class="legend"><span>── calls</span><span>- - implemented by</span><span><i style="background:#C62828"></i>writes a log</span><span><i style="background:#F37021;border-radius:50%"></i>HTTP endpoint</span></div></header>
<main><div id="cy"></div><aside id="info"><h2>Click a function</h2>
<p class="hint">Each box is a class; each node inside is a function. Arrows are real calls, read from the compiled code. Click a function to see the values around it and to highlight what it calls and who calls it.</p>
<p class="hint">Built by <code>tools/callgraph.py</code> from <code>javap</code>. Nothing leaves your laptop.</p></aside></main>
<script>/*VENDOR*/</script>
<script>
const G=/*DATA*/;
const legend=document.getElementById('legend');
for(const [p,c] of Object.entries(G.packages)){const s=document.createElement('span');s.innerHTML=`<i style="background:${c}"></i>${p}`;legend.appendChild(s)}
const dark=matchMedia('(prefers-color-scheme: dark)').matches;
const cy=cytoscape({container:document.getElementById('cy'),elements:[...G.nodes,...G.edges],wheelSensitivity:0.25,
style:[
{selector:'node[kind="class"]',style:{'label':'data(label)','text-valign':'top','text-halign':'center','font-size':14,'font-weight':'bold',
 'color':dark?'#e6e9ef':'#1d2433','background-color':'data(color)','background-opacity':0.07,'border-color':'data(color)','border-width':1.5,
 'shape':'round-rectangle','padding':14,'text-margin-y':-4}},
{selector:'node[kind="method"]',style:{'label':'data(label)','font-size':13,'color':'#fff','background-color':'data(color)','shape':'round-rectangle',
 'width':'label','height':28,'padding':10,'text-valign':'center','font-family':'ui-monospace,Menlo,Consolas,monospace'}},
{selector:'node[?logs]',style:{'border-width':3,'border-color':'#C62828'}},
{selector:'node[kind="method"][endpoint != ""]',style:{'shape':'round-tag','background-color':'#F37021'}},
{selector:'edge',style:{'width':1.6,'line-color':dark?'#5b6475':'#9aa3b2','target-arrow-color':dark?'#5b6475':'#9aa3b2','target-arrow-shape':'triangle','curve-style':'bezier','arrow-scale':0.9}},
{selector:'edge[kind="impl"]',style:{'line-style':'dashed','target-arrow-shape':'triangle-backcurve'}},
{selector:'.faded',style:{'opacity':0.12}},
{selector:'node.focus',style:{'border-width':4,'border-color':'#F37021'}},
{selector:'edge.out',style:{'line-color':'#F37021','target-arrow-color':'#F37021','width':3}},
{selector:'edge.in',style:{'line-color':'#2F5597','target-arrow-color':'#2F5597','width':3}}],
layout:{name:'dagre',rankDir:'LR',nodeSep:18,rankSep:70,padding:20}});
const esc=s=>String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const list=(t,a,mono=true)=>a&&a.length?`<h3>${t}</h3><ul>${a.map(x=>`<li${mono?' class="mono"':''}>${esc(x)}</li>`).join('')}</ul>`:'';
function show(n){const d=n.data(),i=document.getElementById('info');
 if(d.kind==='class'){i.innerHTML=`<h2>${esc(d.label)}</h2><div class="sub">${esc(d.ckind)} · ${esc(d.pkg)} · ${esc(d.source)}</div>`+
  list('Annotations',d.annotations)+list('Implements',d.implements)+list('Fields (state)',d.fields)+
  `<h3>Functions</h3><ul>${n.children().map(c=>`<li class="mono">${esc(c.data('label'))}</li>`).join('')||'<li class="hint">none (data only)</li>'}</ul>`;return}
 i.innerHTML=`<h2>${esc(d.cls)}.${esc(d.label)}${d.logs?'<span class="badge" style="background:#C62828">logs</span>':''}${d.endpoint?'<span class="badge">endpoint</span>':''}</h2>`+
 `<div class="sub mono">${esc(d.header)}</div><div class="sub">${esc(d.source)}${d.line?':'+d.line:''}</div>`+
 list('Annotations',d.annotations)+list('Parameters (in)',d.params)+`<h3>Returns (out)</h3><ul><li class="mono">${esc(d.returns)}</li></ul>`+
 list('Fields it reads',d.fields_read)+list('Fields it writes',d.fields_written)+list('Constants and messages',d.constants)+
 list('Calls (in this project)',d.calls)+(d.called_by.length?list('Called by',d.called_by):'<h3>Called by</h3><ul><li class="hint">nothing in this project (an entry point, called by the framework, or dead code)</li></ul>')+list('Library calls',d.external)}
function focus(n){cy.elements().removeClass('faded focus out in');if(n.data('kind')!=='method'){show(n);return}
 const out=n.outgoers('edge'),inc=n.incomers('edge');const keep=n.union(out).union(inc).union(out.targets()).union(inc.sources());
 const parents=keep.nodes().parents();cy.elements().not(keep.union(parents)).addClass('faded');n.addClass('focus');out.addClass('out');inc.addClass('in');show(n)}
cy.on('tap','node',e=>focus(e.target));
cy.ready(()=>{const h=decodeURIComponent(location.hash.slice(1));if(!h)return;const [c,m]=h.split('.');
 const n=cy.nodes().filter(x=>x.data('cls')===c&&x.data('label')===m+'()');if(n.length)focus(n[0])});cy.on('tap',e=>{if(e.target===cy)cy.elements().removeClass('faded focus out in')});
document.getElementById('fit').onclick=()=>cy.fit(undefined,20);
document.getElementById('reset').onclick=()=>{cy.elements().removeClass('faded focus out in');cy.fit(undefined,20)};
document.getElementById('q').oninput=e=>{const q=e.target.value.toLowerCase();cy.elements().removeClass('faded');if(!q)return;
 const hit=cy.nodes().filter(n=>(n.data('label')+' '+(n.data('cls')||'')).toLowerCase().includes(q));
 cy.elements().not(hit.union(hit.parents())).addClass('faded');if(hit.length===1)focus(hit[0])};
</script></body></html>"""

if __name__ == "__main__":
    main()
