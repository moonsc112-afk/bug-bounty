# BAC matrix: <target>

- Date:
- Scope:
- Accounts: admin / userA / userB / anonymous
- Session files:

| # | Request | Identity | Target object | Expected | Observed | Status | Evidence |
|---|---|---|---|---|---|---|---|
| 1 | GET /api/orders/{id} | userA | userB order | 403/404 | | todo | |
| 2 | PATCH /api/users/{id} | userA | userB profile | 403 | | todo | |
| 3 | GET /api/admin/users | userA | all users | 403 | | todo | |
| 4 | POST /api/users/{id}/role | userA | own profile | 403 | | todo | |
| 5 | GET /api/tenant/users | admin | tenant 2 | 403 | | todo | |

Status legend: `todo`, `tested`, `deny`, `vuln`, `na`.

## Coverage summary

- Total rows:
- Tested:
- Denied:
- Vuln:
- N/A:
- Open todos:

## Notes

- Use real object IDs from the target, not placeholders.
- Every `vuln` row needs an evidence file under `evidence/`.
