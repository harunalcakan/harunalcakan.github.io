"""One-time, additive restoration from the exact pre-v2 snapshot.
Never run automatically on build/save: subsequent intentional editor deletions must persist.
"""
import argparse
import copy
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from build import ROOT, validate

SNAPSHOT = ROOT / "content/legacy_snapshot.json"
MARKER = "legacy-8a8b15e"
AS_OF = "2026-09-03"

def restore(data, old):
    d = copy.deepcopy(data)
    if MARKER in d.get("migrations", []):
        return d
    def fill(target, prior):
        for key, value in prior.items():
            if key not in target:
                target[key] = copy.deepcopy(value)
    def merge(items, prior, key):
        for p in prior:
            match = next((x for x in items if x.get(key) == p.get(key)), None)
            if match is None:
                items.append(copy.deepcopy(p))
            else:
                fill(match, p)
    for kind in ("articles", "conferences"):
        merge(d["publications"][kind], old["en"]["publications"][kind], "title")
    for lang, locale in d["locales"].items():
        prior = old[lang]
        for key, match in (("education", "degree"), ("workExperience", "role"), ("teaching", "course"), ("projects", "code"), ("researchAreas", "id"), ("literatureNotes", "title"), ("news", "title")):
            merge(locale[key], prior[key], match)
        fill(locale["thesis"], prior["thesis"])
        for project in locale["projects"]:
            previous = next((x for x in prior["projects"] if x["code"] == project["code"]), None)
            if previous and not project.get("status") and previous.get("status"):
                project["status"] = previous["status"]
                project["statusAsOf"] = AS_OF
        method = locale["methods"]
        phy = prior["skillMatrix"]["experimental"]["skills"][0]
        if phy not in method["experimental"]:
            method["experimental"].append(phy)
        for key, previous in (("software", prior["tools"]["softwareItems"]), ("hardware", prior["tools"]["hardwareItems"])):
            items = method.setdefault(key, [])
            items.extend(x for x in previous if x not in items)
        interests = locale["researchInterests"]
        interests.extend(x for x in prior["researchInterests"] if x not in interests)
        locale.setdefault("notesIntro", prior["literatureNotesIntro"])
        locale.setdefault("notesEmpty", prior["sections"]["literatureNotesEmpty"])
    for concept in old["en"]["tools"]["developed"]:
        name = concept["name"]
        if any(x["name"].casefold() == name.casefold() for x in d["software"]):
            continue
        tr = next(x for x in old["tr"]["tools"]["developed"] if x["name"] == name)
        d["software"].append({"name": name, "status": "draft", "acronym": "",
            "en": {"description": concept["description"], "features": []},
            "tr": {"description": tr["description"], "features": []}, "link": ""})
    # The original draft index remains intact; the active software list is the editor's source.
    d.setdefault("migrations", []).append(MARKER)
    return validate(d)

def migrate(path=ROOT/"content/site.json", snapshot=SNAPSHOT, backup_dir=ROOT/".local-backups"):
    path = Path(path)
    original = path.read_bytes()
    data = json.loads(original)
    updated = restore(data, json.loads(Path(snapshot).read_text(encoding="utf-8")))
    if data == updated:
        print("Restoration already applied; no content changed.")
        return None
    backup = Path(backup_dir) / ("before-restore-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    backup.mkdir(parents=True)
    (backup/"site.json").write_bytes(original)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        json.dump(updated, f, ensure_ascii=False, indent=2); f.write("\n")
    os.replace(f.name, path)
    print(f"Restored missing records. Backup: {backup}")
    return backup

if __name__ == "__main__":
    migrate()
