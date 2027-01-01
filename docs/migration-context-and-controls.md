# Migration context and controls

> **Draft, fictional scenario.** This page describes what should be understood and controlled in a real migration. Unless marked "built", nothing here has been built or tested in this project.

## 1. Understand

| Question | In this scenario |
|---|---|
| Which records are critical? | SOPs, CAPAs, deviations, validation records, quality agreements and supplier audit reports |
| What decisions depend on them? | Which procedure is current, whether a deviation or CAPA is closed, whether a supplier stays qualified |
| Data flow | On-premises SharePoint, then the migration tool, then SharePoint Online. Inventories are exported from both ends and compared. |
| Dependencies | User identities and groups, permission mapping, time zone settings, migration tool configuration, retention settings, backup and restore |

## 2. Prevent before detecting

The reconciliation script finds differences after migration. These controls aim to stop them happening.

| Risk | Prevention before migration | Detection after |
|---|---|---|
| Author or date overwritten | Set the migration tool to preserve them, and confirm in a trial run | Reconciliation (built) |
| Dates shifted | Agree the time zone of source, tool and target | Reconciliation (built) |
| Permissions widened | Approve the user and group mapping | Reconciliation (built) |
| Unsupported file types | Pre-migration scan and a business decision on each | Migration log and reconciliation (built) |
| Version history lost | Configure version migration and set version limits to suit | Reconciliation compares version numbers (built) |

A **trial migration** on a copy, with its exceptions resolved, comes before the real run. Source content is frozen during the real run.

## 3. Is the inventory complete?

The script compares two inventory files. It cannot tell if a file was left out of both, or out of the source export.

Before relying on a result:

- compare the source inventory count for each library with a count taken independently, such as a SharePoint storage or library report
- explain every difference, including hidden, checked-out and recycle bin items
- record who did the check and when

## 4. Not compared by the script

| Item | What a real migration would need |
|---|---|
| Custom metadata columns | Add them to the comparison |
| Content of earlier versions | Check by risk, beyond the version number |
| Sharing links and external sharing | Separate permission report |
| Retention labels and records settings | Configuration check |
| Audit history | Decide what must be kept, and where |
| Electronic signatures and approval history | Confirm each stays linked to its record |

**Content hashes:** SharePoint Online can change Office files on upload, for example by writing library properties into them. A hash can then differ although the content has not. A real project would need a documented way to check such files, such as comparing extracted content.

## 5. After go-live

- Review permissions and privileged access at a frequency based on risk.
- Check that retention and versioning settings are still in place.
- Reassess when the platform, identity setup, library structure or intended use changes.
