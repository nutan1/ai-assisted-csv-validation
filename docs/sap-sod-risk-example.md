# Worked example: a segregation of duties risk in SAP

> **Concept, illustrative only.** This example has not been built or tested in this project. It uses no real company data or roles. Check transactions against your own system and rule set.

The four steps (Understand, Assess, Control, Assure) follow Mark Vogels, *Risk-Based Data Integrity* (2026). The wording and the SAP application are my own.

## The conflict

One user can change inspection limits (QP02) and make the usage decision that releases the batch (QA11).

## The four steps

| Step | In this example |
|---|---|
| Understand | Batch release depends on the limits being correct. Map who can change them, how changes are approved and which inspection lots pick them up. |
| Assess | A limit could be loosened so a failing result passes. Check what already stops this, such as change approval. |
| Control | Keep the two in separate roles and run the risk check before access is granted. Any exception needs an owner, an approval and an expiry date. |
| Assure | Test that the user cannot do both, including through emergency access. Review role changes, and sample evidence that any mitigating control ran before release. |

## Where rules, AI and people fit

- **Rules** detect defined conflicts.
- **AI** may help read exception justifications and flag weak ones. It does not replace the rule check.
- **People** review every conflict and decide. QA approves GxP-relevant decisions with evidence.

## Is the conflict list complete?

Reviewing the flagged list cannot show what is missing from it. Completeness needs its own evidence:

- reconcile the user and role extract to the source system
- have the rule set reviewed and approved
- plant known conflicts and confirm all are found
- check a sample of users who were not flagged

These checks give evidence, not proof, and only for the conflicts the rule set defines.
