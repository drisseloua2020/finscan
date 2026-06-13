# Database

The backend currently runs with an in-memory scanner repository so the product can be evaluated immediately. The production schema in `schema.sql` is designed for PostgreSQL and captures:

- Symbol fundamentals
- Quotes and bars
- News/catalyst intelligence
- Market context snapshots
- Scanner runs and ranked results
- Alerts
- Audit events

Apply locally with:

```bash
psql "$DATABASE_URL" -f backend/app/db/schema.sql
```
