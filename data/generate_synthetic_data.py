#!/usr/bin/env python3
"""
Generate SYNTHETIC SharePoint migration data for 3 fictional sites.

Nothing here comes from a real company, person or document.
Standard library only. Fixed seed, so the output is identical on every run.

Outputs (in data/synthetic/):
  sites.csv                     site descriptions (input for the GxP classifier)
  source_inventory.csv          documents before migration (on-premises)
  target_inventory.csv          documents after migration (SharePoint Online), with planted defects
  migration_log.csv             what the migration tool reported (it misses most defects, as real tools do)
  answer_key.csv                the 10 planted issues (ground truth for testing the tools)
  site_classification_key.csv   expected site-level GxP decision
  library_classification_key.csv expected library-level GxP decision

Run:  python data/generate_synthetic_data.py
"""
import copy
import csv
import hashlib
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
OUT = Path(__file__).parent / "synthetic"
OUT.mkdir(exist_ok=True)
rng = random.Random(SEED)

USERS = ["Alex Morgan", "Priya Shah", "Jordan Lee", "Sam Rivera", "Taylor Kim", "Casey Brooks",
         "Morgan Diaz", "Riley Chen", "Jamie Patel", "Avery Stone", "Drew Nguyen", "Quinn Foster"]
MIGRATION_ACCOUNT = "svc-migration"
SUPPLIERS = ["Alder Packaging", "Birch Plastics", "Cedar Sterilization", "Dune Labels",
             "Elm Components", "Fir Electronics", "Gale Materials", "Heath Chemicals"]

FIELDS = ["doc_id", "site_id", "site_name", "library", "file_name", "file_type", "size_kb", "version",
          "created_by", "created_date", "modified_by", "modified_date", "permission_group", "content_hash"]

# ---------------------------------------------------------------- library specification
sop_topics = ["Document Control", "Change Control", "Deviation Management", "CAPA Management",
              "Internal Audits", "Training Records", "Supplier Qualification", "Complaint Handling",
              "Equipment Calibration", "Records Retention", "Electronic Signatures", "Data Integrity",
              "Risk Management", "Management Review"]
sops = [(f"SOP-QA-{i+1:03d} {t}", ".docx", None) for i, t in enumerate(sop_topics)]
# ISS-08: exact duplicate of SOP-QA-003 sitting in the same library
sops.append((f"SOP-QA-003 {sop_topics[2]} (copy)", ".docx", f"SOP-QA-003 {sop_topics[2]}"))

capa_topics = ["Label mix-up", "Calibration overdue", "Supplier late delivery", "Training gap", "Seal failure",
               "Documentation error", "Cleaning record gap", "Out-of-spec result", "Packaging defect", "Audit finding"]
capas = [(f"CAPA-2023-{i+1:03d} {t}", ".pdf" if i % 2 else ".docx", None) for i, t in enumerate(capa_topics)]

dev_topics = ["Temperature excursion", "Missing signature", "Wrong batch label", "Equipment alarm", "Late review",
              "Unapproved change", "Sample mix-up", "Record correction", "Power outage", "Line clearance miss"]
devs = [(f"DEV-2023-{i+1:03d} {t}", ".docx", None) for i, t in enumerate(dev_topics)]

val_topics = ["Validation Plan - LIMS", "URS - eQMS", "IQ Protocol - eQMS", "OQ Protocol - eQMS", "PQ Protocol - eQMS",
              "RTM - LIMS", "Validation Summary Report - LIMS", "Risk Assessment - MES", "Test Evidence Log - MES",
              "Periodic Review - LIMS"]
vals = [(f"VAL-{i+1:03d} {t}", [".docx", ".pdf", ".xlsx"][i % 3], None) for i, t in enumerate(val_topics)]

policies = ["Code of Conduct", "Remote Work", "Leave", "Expenses", "Travel", "Recruitment",
            "Performance Review", "Benefits Overview"]
pol = [(f"HR-POL-{i+1:02d} {t}", ".docx" if i % 2 else ".pdf", None) for i, t in enumerate(policies)]
notes = [(f"Team Meeting Notes 2024-{m:02d}", ".docx", None) for m in range(1, 11)] + \
        [("Holiday Calendar 2024", ".xlsx", None), ("Team Rota 2024", ".xlsx", None)]
roles = ["Engineer", "Analyst", "Coordinator", "Manager", "Technician", "Specialist", "Administrator", "Intern", "Director"]
onb = [(f"Onboarding Checklist - {r}", ".docx", None) for r in roles]
# ISS-09: exact duplicate in the same library
onb.append((f"Onboarding Checklist - {roles[1]} (copy)", ".docx", f"Onboarding Checklist - {roles[1]}"))

agreements = [(f"QA-AGR-{i+1:02d} {SUPPLIERS[i]} Quality Agreement", ".pdf" if i % 2 else ".docx", None) for i in range(8)]
# ISS-10: superseded agreement left in the live library
agreements[2] = (f"QA-AGR-03 {SUPPLIERS[2]} Quality Agreement (SUPERSEDED v1)", ".pdf", None)
audits = [(f"AUD-2024-{i+1:02d} {SUPPLIERS[i]} Audit Report", ".pdf", None) for i in range(5)] + \
         [("AUD-2015-01 Legacy Audit Tracker", ".wk4", None)]   # ISS-07: unsupported legacy format
marketing = [(f"Supplier Brochure - {SUPPLIERS[i]}", ".pptx" if i % 2 else ".pdf", None) for i in range(6)]
contacts = [("Approved Supplier Contact List 2024", ".xlsx", None), ("Procurement Contacts - EMEA", ".xlsx", None),
            ("Procurement Contacts - Americas", ".xlsx", None), ("Supplier Onboarding Form", ".docx", None),
            ("Supplier Holiday Closures 2024", ".xlsx", None)]

# (site_id, site_name, library, permission group, expected GxP class, rationale, items)
SPEC = [
    ("S01", "Quality Documents", "SOPs", "QA-Team", "GxP", "Controlled procedures of the quality system.", sops),
    ("S01", "Quality Documents", "CAPA Records", "QA-Team", "GxP", "Corrective and preventive action records.", capas),
    ("S01", "Quality Documents", "Deviation Reports", "QA-Team", "GxP", "Deviation records from manufacturing.", devs),
    ("S01", "Quality Documents", "Validation Documents", "QA-Validation", "GxP", "Computer system validation records.", vals),
    ("S02", "HR and Team Collaboration", "Policies", "HR-Team", "non-GxP", "General HR policies, no regulated activity.", pol),
    ("S02", "HR and Team Collaboration", "Team Calendars & Notes", "All-Employees", "non-GxP", "Meeting notes and calendars.", notes),
    ("S02", "HR and Team Collaboration", "Onboarding", "HR-Team", "non-GxP", "General onboarding material.", onb),
    ("S03", "Supplier Management", "Quality Agreements", "QA-Supplier-Quality", "GxP", "Quality agreements define supplier obligations for product quality.", agreements),
    ("S03", "Supplier Management", "Supplier Audit Reports", "QA-Team", "GxP", "Supplier audit evidence used in qualification decisions.", audits),
    ("S03", "Supplier Management", "Marketing Collateral", "Marketing-Team", "non-GxP", "Promotional material, no quality decisions.", marketing),
    ("S03", "Supplier Management", "Supplier Contacts", "Procurement", "non-GxP", "Contact lists, no quality decisions.", contacts),
]
SITE_DESCRIPTIONS = {
    "S01": ("Quality Documents", "Quality",
            "Controlled documents for the quality management system, including procedures, corrective actions, "
            "deviation reports and validation documentation for the manufacturing sites."),
    "S02": ("HR and Team Collaboration", "Human Resources",
            "Company policies, team meeting notes, onboarding material and shared calendars for HR and general staff."),
    "S03": ("Supplier Management", "Procurement and Quality",
            "Supplier agreements and audit reports used by the quality and procurement teams, "
            "plus supplier brochures and contact lists."),
}
SITE_KEY = {
    "S01": ("GxP", "no", "Every library holds quality system or validation records."),
    "S02": ("non-GxP", "no", "No library supports a regulated activity. Still reviewed by a person: a wrong call here removes a site from validation scope."),
    "S03": ("Mixed", "yes", "Quality agreements and audit reports are GxP. Marketing and contacts are not. A person must decide the split."),
}


# ---------------------------------------------------------------- helpers
def rand_dt(start, end):
    return start + timedelta(seconds=rng.randint(0, int((end - start).total_seconds())))


def fmt(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def content_hash(key):
    return hashlib.sha256(f"{key}|content".encode()).hexdigest()[:16]


# ---------------------------------------------------------------- build source inventory
source, by_lib, counter = [], {}, 0
for site_id, site_name, library, perm, _cls, _why, items in SPEC:
    for name, ext, dup_of in items:
        counter += 1
        h = content_hash(dup_of or name)
        created = rand_dt(datetime(2016, 1, 1), datetime(2024, 6, 30))
        modified = min(created + timedelta(days=rng.randint(0, 900), hours=rng.randint(0, 23), minutes=rng.randint(0, 59)),
                       datetime(2024, 11, 30, 17, 0))
        doc = {"doc_id": f"DOC-{counter:04d}", "site_id": site_id, "site_name": site_name, "library": library,
               "file_name": name + ext, "file_type": ext, "size_kb": 40 + int(h, 16) % 3960,
               "version": rng.randint(1, 6), "created_by": rng.choice(USERS), "created_date": created,
               "modified_by": rng.choice(USERS), "modified_date": modified, "permission_group": perm,
               "content_hash": h}
        source.append(doc)
        by_lib.setdefault(library, []).append(doc)

# source-side adjustments needed for specific planted issues
by_lib["SOPs"][6]["version"] = 5                                   # ISS-02 needs a real version history
d = by_lib["Validation Documents"][5]                              # ISS-04 needs a time that crosses midnight when shifted
d["created_date"] = d["created_date"].replace(hour=2, minute=30, second=0)
d["modified_date"] = max(d["modified_date"], d["created_date"] + timedelta(days=1))
d = by_lib["Quality Agreements"][2]                                # ISS-10 stale superseded agreement
d["created_date"], d["modified_date"] = datetime(2015, 3, 10, 9, 0, 0), datetime(2017, 4, 2, 14, 30, 0)

# ---------------------------------------------------------------- build target inventory with planted defects
target = copy.deepcopy(source)
tindex = {t["doc_id"]: t for t in target}
issues = []


def plant(issue_id, doc, issue_type, desc, detectable_by, severity, human_action):
    issues.append({"issue_id": issue_id, "site_id": doc["site_id"], "library": doc["library"], "doc_id": doc["doc_id"],
                   "file_name": doc["file_name"], "issue_type": issue_type, "description": desc,
                   "detectable_by": detectable_by, "severity": severity, "expected_human_action": human_action})


d = by_lib["CAPA Records"][4]                                       # ISS-01 silently missing
target.remove(tindex[d["doc_id"]])
plant("ISS-01", d, "missing_document", "Document absent after migration. Not reported in the migration log.",
      "reconciliation", "critical", "Investigate, restore from source, document a deviation.")

d = by_lib["SOPs"][6]                                               # ISS-02 version history lost
tindex[d["doc_id"]]["version"] = 1
plant("ISS-02", d, "version_history_lost", "Source version 5, target version 1.",
      "reconciliation", "major", "Restore version history or document a justified deviation.")

d = by_lib["Deviation Reports"][2]                                  # ISS-03 modified_by overwritten
tindex[d["doc_id"]]["modified_by"] = MIGRATION_ACCOUNT
plant("ISS-03", d, "modified_by_overwritten", "Modified By replaced by the migration service account.",
      "reconciliation", "major", "Restore original author attribution (ALCOA: attributable).")

d = by_lib["Validation Documents"][5]                               # ISS-04 time zone shift
tindex[d["doc_id"]]["created_date"] = fmt(d["created_date"] - timedelta(hours=5))
plant("ISS-04", d, "timezone_date_shift", "Created date moved back 5 hours, changing the calendar day.",
      "reconciliation", "major", "Correct the date, check whether other records were shifted.")

d = by_lib["Validation Documents"][8]                               # ISS-05 corrupted content
tindex[d["doc_id"]]["content_hash"] = content_hash("corrupted-" + d["doc_id"])
tindex[d["doc_id"]]["size_kb"] = max(1, d["size_kb"] // 2)
plant("ISS-05", d, "content_hash_mismatch", "Content hash differs and file size is about half of the source.",
      "reconciliation", "critical", "Re-migrate from source, verify the hash, document a deviation.")

d = by_lib["Quality Agreements"][1]                                 # ISS-06 permission widened
tindex[d["doc_id"]]["permission_group"] = "All-Employees"
plant("ISS-06", d, "permission_mismatch", "Restricted to QA-Supplier-Quality in source, open to All-Employees in target.",
      "reconciliation", "critical", "Restore the restriction, assess whether anyone accessed the file.")

d = by_lib["Supplier Audit Reports"][5]                             # ISS-07 unsupported type, logged
target.remove(tindex[d["doc_id"]])
plant("ISS-07", d, "unsupported_file_type", "Legacy .wk4 file skipped by the migration tool. Reported in the log.",
      "migration_log + reconciliation", "minor", "Business decides: convert to a supported format or archive with justification.")

d = by_lib["SOPs"][14]                                              # ISS-08 duplicate (built in the source)
plant("ISS-08", d, "duplicate_file", "Exact copy of SOP-QA-003, identical content hash.",
      "source_inventory_analysis", "minor", "Document owner decides which copy is kept. Nothing is deleted automatically.")

d = by_lib["Onboarding"][9]                                         # ISS-09 duplicate (built in the source)
plant("ISS-09", d, "duplicate_file", "Exact copy of an onboarding checklist, identical content hash.",
      "source_inventory_analysis", "minor", "Site owner decides. Not in validation scope if the site is non-GxP.")

d = by_lib["Quality Agreements"][2]                                 # ISS-10 stale document (built in the source)
plant("ISS-10", d, "stale_superseded_document", "Marked SUPERSEDED, last modified in 2017, still in the live library.",
      "source_inventory_analysis", "minor", "Quality decides: archive or retain. Retention rules apply.")

issues.sort(key=lambda i: i["issue_id"])

# ---------------------------------------------------------------- migration log
log, ts = [], datetime(2025, 1, 18, 22, 0, 0)
warn_ids = {by_lib["Policies"][3]["doc_id"], by_lib["SOPs"][9]["doc_id"], by_lib["Supplier Contacts"][1]["doc_id"]}
for doc in source:
    ts += timedelta(seconds=rng.randint(2, 9))
    if doc["file_type"] == ".wk4":
        log.append((fmt(ts), doc["doc_id"], "ERROR", "Unsupported file type .wk4. Item skipped."))
    elif doc["doc_id"] in warn_ids:
        log.append((fmt(ts), doc["doc_id"], "WARN", "Path length close to limit. Item migrated."))
    else:
        log.append((fmt(ts), doc["doc_id"], "INFO", "Item migrated."))
# A missing document with an INFO line would be unrealistic, so ISS-01 gets no line at all.
log = [row for row in log if row[1] != issues[0]["doc_id"]]


# ---------------------------------------------------------------- self-check: planted defects == actual differences
def flat(doc):
    out = dict(doc)
    for k in ("created_date", "modified_date"):
        if not isinstance(out[k], str):
            out[k] = fmt(out[k])
    return out


src_flat = {d["doc_id"]: flat(d) for d in source}
tgt_flat = {d["doc_id"]: flat(d) for d in target}
differing = {i for i in src_flat if i not in tgt_flat or src_flat[i] != tgt_flat[i]}
expected = {i["doc_id"] for i in issues if "reconciliation" in i["detectable_by"]}
assert differing == expected, f"planted defects do not match actual differences: {differing ^ expected}"
assert len(source) == 100 and len(target) == 98 and len(issues) == 10
assert len({d["content_hash"] for d in source}) == 98   # exactly two duplicate pairs


# ---------------------------------------------------------------- write files
def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def inv_rows(docs):
    return [[flat(d)[k] for k in FIELDS] for d in docs]


write("source_inventory.csv", FIELDS, inv_rows(source))
write("target_inventory.csv", FIELDS, inv_rows(target))
write("migration_log.csv", ["timestamp", "doc_id", "level", "message"], log)

ik = list(issues[0].keys())
write("answer_key.csv", ik, [[i[k] for k in ik] for i in issues])

site_rows = []
for sid, (name, dept, desc) in SITE_DESCRIPTIONS.items():
    libs = [s[2] for s in SPEC if s[0] == sid]
    titles = [d["file_name"] for d in source if d["site_id"] == sid and "(copy)" not in d["file_name"]]
    sample = rng.sample(titles, 8)
    site_rows.append([sid, name, dept, desc, "; ".join(libs), "; ".join(sample)])
write("sites.csv", ["site_id", "site_name", "owner_department", "description", "libraries", "sample_titles"], site_rows)

write("site_classification_key.csv", ["site_id", "site_name", "expected_classification", "human_decision_required", "rationale"],
      [[sid, SITE_DESCRIPTIONS[sid][0], *SITE_KEY[sid]] for sid in SITE_KEY])
write("library_classification_key.csv", ["site_id", "library", "expected_classification", "rationale"],
      [[s[0], s[2], s[4], s[5]] for s in SPEC])

print(f"Source documents: {len(source)}  |  Target documents: {len(target)}  |  Planted issues: {len(issues)}")
for sid in SITE_DESCRIPTIONS:
    print(f"  {sid}: source {sum(d['site_id']==sid for d in source)}, target {sum(d['site_id']==sid for d in target)}")
print("Self-check passed: every planted defect is a real source/target difference, and nothing else differs.")
print(f"Files written to {OUT}")
