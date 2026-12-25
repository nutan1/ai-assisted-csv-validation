# AI in computer system validation: a dashboard

A one-page guide for CSV (computer system validation) engineers in regulated health industries. It shows where AI helps across the validation lifecycle, where a person must decide, and how to move from trying AI to running it under control.

Live page: https://nutan1.github.io/ai-assisted-csv-validation/dashboard/

## What is on the page
- A project selector: a generic view, the synthetic SharePoint proof of concept (measured), and two clearly labelled example projects.
- 13 validation activities, with what AI does, the benefit, the main risk and the human control. Switch between pharma, medical device and digital health.
- Two graphs: measured accuracy from the proof of concept, and a calculator that estimates time saved from your own hours. The calculator starts with example numbers, not measurements.
- A four-stage path from learning to operating AI under control.
- Risks and the control for each.
- One worked example with measured results: https://github.com/nutan1/ai-assisted-csv-validation

## Important
The AI-fit ratings and controls are the author's professional judgement, not industry statistics. The only measured figures come from a small proof of concept on synthetic data. Teaching aid only, not regulatory or legal advice.

## How to update
Everything on the page is in `index.html`. `preview.png` is the picture LinkedIn shows when the link is shared. Near the bottom: `ACT` holds the 13 activities, `DOMAINS` the three settings, and `PROJECTS` the projects. To add a project, copy one block in `PROJECTS`, give it a new `id` and name, and list the activities in scope under `items` using the activity keys (`gxp`, `urs`, `rtm`, `mig`, `evid`, `dev`, `chg`, `sup`, `sop`, `per`, `insp`, `vsr`, `sign`). Each item has a status (`Measured`, `Pilot` or `Planned`) and a note. Only use `Measured` for results you actually measured. The graphs use `ACC` (measured results, change only with new measurements) and `TIME` (example hours). Edit the text between the quotation marks, commit, and the live page updates in about a minute.

## Author
Nutan Majge, Computer System Validation Lead.
