#!/usr/bin/env python3
"""Test inherited layouts and an editable revision on synthetic artwork only."""
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

COMPOSE = Path(__file__).resolve().with_name("compose.py")
SKILLS = COMPOSE.parents[2]
COPYCHECK = SKILLS / "commercial-typography/scripts/check_svg_copy.py"

NS = "{http://www.w3.org/2000/svg}"
XLINK = "{http://www.w3.org/1999/xlink}href"

def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)

def run(template, output, *args):
    subprocess.run([sys.executable, str(COMPOSE), template, str(output), *map(str, args)], check=True)

def tree(path):
    return ET.parse(path).getroot()

def groups(root):
    return {item.get("id"): item for item in root if item.tag == NS + "g"}

def asset(root):
    return next(root.iter(NS + "image")).attrib[XLINK]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    with TemporaryDirectory(prefix="miku-layout-") as tmp:
        base = Path(tmp)
        out = base / "proof"
        run("all", out, "--proof")
        names = {f"T{i:02}" for i in range(1, 13)}
        require({p.stem for p in out.glob("T*.svg")} == names, "template set")
        for name in sorted(names):
            r = tree(out / f"{name}.svg")
            require(list(groups(r)) == ["background","artwork","ornaments","typography"], name)
            require(any("LAYOUT PROOF" in (n.text or "") for n in r.iter(NS + "text")), name)
        placeholder = base / "placeholder.svg"
        placeholder.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80"><circle cx="40" cy="40" r="35" fill="#96D8D5"/></svg>', encoding="utf-8")
        baseline = digest(placeholder)
        jobfile = base / "job.json"
        job = {"identity":"SYNTHETIC QA","product":"SYNTHETIC QA",
               "T01":{"title":"排版空跑","images":{"hero":"placeholder.svg"}}}
        jobfile.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
        run("T01", base / "before", "--job", jobfile, "--proof")
        job["T01"]["title"] = "排版修订"
        jobfile.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
        run("T01", base / "after", "--job", jobfile, "--proof")
        before = tree(base / "before/T01.svg")
        after = tree(base / "after/T01.svg")
        require(asset(before) == asset(after) and baseline == digest(placeholder), "artwork remapped")
        require("排版修订" in [n.text for n in after.iter(NS + "text")], "copy not updated")
        require(all(ET.tostring(groups(before)[name]) == ET.tostring(groups(after)[name])
                    for name in ["background","artwork","ornaments"]), "non-text layer drifted")
        contract = base / "approved-copy.json"
        lines = [n.text for n in groups(after)["typography"]]
        contract.write_text(json.dumps({"lines":lines,"edit_lines":[2]}, ensure_ascii=False), encoding="utf-8")
        check = [sys.executable, str(COPYCHECK), str(base / "after/T01.svg"),
                 str(contract), "--baseline", str(base / "before/T01.svg")]
        subprocess.run(check, check=True)
        groups(after)["artwork"].set("opacity", "0.5")
        ET.ElementTree(after).write(base / "after/T01.svg", encoding="utf-8")
        failed = subprocess.run(check, capture_output=True, text=True)
        require(failed.returncode == 2 and "frozen layer changed: artwork" in failed.stdout,
                "cross-skill checker did not detect unapproved artwork drift")
        project_out = base / "miku-proof"
        project = COMPOSE.parents[1] / "tests/fixtures/legacy-layout"
        run("all", project_out, "--project", "miku-day", "--project-dir", project, "--proof")
        plan = project / "fixture-plan.md"
        rows = re.findall(r"^\|(\d{2})\|(T\d{2}) (\d+):(\d+)\|",
                          plan.read_text(encoding="utf-8-sig"), re.M)
        require(len(rows) == 24, "24-plan source rows")
        require({p.stem for p in project_out.glob("*.svg")} ==
                {f"{i}-{t}" for i,t,_,_ in rows}, "numbered project set")
        def project_svg(stem):
            return tree(project_out / f"{stem}.svg")
        for i,t,w,h in rows:
            r = project_svg(f"{i}-{t}")
            require(int(r.get("width")) * int(h) == int(r.get("height")) * int(w),
                    "project ratio " + i)
            require(list(groups(r)) == ["background","artwork","ornaments","typography"],
                    "project layering " + i)
        def slots(stem):
            return {el.get("id") for el in groups(project_svg(stem))["artwork"]}
        require(slots("18-T08") == {"mirror", "box", "sticker", "card"}, "MIKU T08 inventory")
        require(not any("variant" in key.casefold() for key in slots("21-T10")),
                "MIKU T10 unsupported variants")
        approved = json.loads((project / "fixture-palette.json")
                              .read_text(encoding="utf-8-sig"))
        t01 = project_svg("01-T01")
        title_colors = {e.get("fill") for e in groups(t01)["typography"]}
        require(approved["character"]["outline"] in title_colors, "approved MIKU title ink")
    print("PASS: 12 generic SVG proofs and 24 synthetic legacy-profile SVG proofs; approved copy revision passed and artwork drift was blocked.")

if __name__ == "__main__":
    main()
