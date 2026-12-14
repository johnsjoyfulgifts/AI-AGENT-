Dev server http://127.0.0.1:8791 (dev data dir rc2-dev-data, bridge flag on, no worker, synthetic data). Page #/employee per role (login by API, UI loaded with the session):
| Role | Nav entry | Send box | Project selector | Run/Retry | Approve/Reject | Tasks seen | Other-project task | XSS payload | Tamil |
|---|---|---|---|---|---|---|---|---|---|
| OWNER | yes | yes | all | 4 | 1/1 | 4 | visible (owner sees all) | inert, title unchanged, 0 injected img | renders |
| MANAGER (admin) | yes | yes | all | 4 | 0 ("Owner decides") | 4 | visible (RC2 admin sees all) | inert | renders |
| STAFF | yes | yes | KG NORTHBAY only | 0 | 0 | 3 | hidden | inert | renders |
| VIEWER | yes | no ("Read-only") | n/a | 0 | 0 | 3 | hidden | inert | renders |
Owner clicked Approve in the UI: approval #1 -> approved (decided_by owner), blocked task 3 -> queued, toast "Approved".
