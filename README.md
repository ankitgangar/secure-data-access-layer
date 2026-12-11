# Build a Secure Data Access Layer with Attribute-Based Controls

## Objective
Implement a simple attribute-based access control (ABAC) layer for a multi-tenant analytics platform, preventing unauthorized access to sample SQLite data.

## ABAC and technology stack
ABAC evaluates attributes of the user, resource, requested action and environment instead of assigning permissions to individual usernames. This project uses Python 3.8+, SQLite (`sqlite3`), JSON, Python logging, a command-line interface and `unittest`. No third-party packages are needed.

## Project structure
| File | Purpose |
|---|---|
| main.py | CLI, policy enforcement and audit logging |
| policy_engine.py | Policy decision point (PDP) |
| database.py | Trusted resource metadata, sample database and queries |
| policies.json | Configurable access policies and clearance levels |
| users.json | Three simulated personas |
| test_abac.py | Automated tests |
| analytics.db | Generated SQLite database |
| audit.log | Generated JSON-lines audit log |
| README.md | Documentation |

## Policy model
- User: user ID, department, tenant, clearance, employment type.
- Resource: table, tenant, department, sensitivity.
- Action: read or write (write is unsupported and denied).
- Environment: local hour (0–23).

Every request must match the user's tenant and satisfy the required sensitivity clearance. Restricted finance and sales data require an employee from the matching department and an hour from 09:00 inclusive to 18:00 exclusive. Low-sensitivity public analytics are available to employees and partners of the same tenant at any hour. Unmatched requests are denied by default. Policies are loaded once at application startup.

The enforcement layer looks up trusted resource metadata, evaluates the policy, logs the decision, and only queries data if allowed. The SQL table name is allowlisted and the tenant filter uses a bound SQL parameter. Both tenants have sample records in each table.

## User personas
| User | Tenant | Department | Clearance | Employment |
|---|---|---|---|---|
| Alice | Company A | Finance | High | Employee |
| Bob | Company B | Sales | Medium | Employee |
| Charlie | Company A | Partner | Low | External partner |

## Run on Windows PowerShell
Open PowerShell in the extracted project folder, then run:

```powershell
python --version
python main.py
```

Choose persona, table, resource tenant, action and simulated hour. Enter `10` for daytime examples or press Enter for the actual local hour. Select `0` in any menu to exit.

## Sample access decisions
All actions are read unless specified.

| Persona | Table | Tenant | Hour | Expected |
|---|---|---|---|---|
| Alice | finance_data | Company A | 10 | ALLOW |
| Bob | sales_data | Company B | 10 | ALLOW |
| Charlie | public_analytics | Company A | 10 | ALLOW |
| Bob | finance_data | Company A | 10 | DENY: cross-tenant |
| Charlie | finance_data | Company A | 10 | DENY: clearance |
| Alice | sales_data | Company A | 10 | DENY: department |
| Alice | finance_data | Company A | 20 | DENY: access hours |
| Alice | finance_data (write) | Company A | 10 | DENY: unsupported action |

## Run automated tests
```powershell
python -m unittest -v
```

Nine tests cover authorized access, department restrictions, tenant isolation, clearance, partner restrictions, environment checks, unsupported actions, default denial, enforcement and audit logging. Integration testing uses a temporary database.

## View audit logs
```powershell
Get-Content .\audit.log
```

Each JSON log entry includes a timestamp, user ID, user and resource tenants, resource, action, environment, decision and reason. Table contents are excluded. The database and log are created automatically when the CLI runs.

## Conclusion
The project demonstrates fine-grained attribute-based decisions, tenant-specific data serving and auditable access control. It is a classroom simulation: selecting personas and hours is not authentication, and direct access to local files is not prevented. A production system would require authenticated identities, server-controlled environment attributes, restricted database access and protected audit storage.
