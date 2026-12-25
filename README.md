# Sales Intelligence

**English** · [Português](README.pt-BR.md)

**Which outreach channel deserves the next hour of work?**

Freelancers usually compare channels by reply rate or by revenue. Neither counts the hours spent on deals that never closed. This tool tracks each company from first contact to payment and compares channels by **cash received per hour worked**, lost deals included.

[**Open the live demo**](https://balchuna.github.io/sales-intelligence/) (in Portuguese) · [Channel query](sql/channels.sql) · [Tests](test_app.py)

![List of fictional companies, next action and deal record](painel.png)

## Reading the example

All 18 companies are fictional. 15 of them completed the 30-day window after first contact.

| First channel | Replies | Accepted / quoted | Cash in 30 days | Cash per hour | Median days to cash |
|---|---:|---:|---:|---:|---:|
| WhatsApp | 4/6 | 2/2 | R$ 1,200 | R$ 72.36 | 7.5 |
| Email | 4/5 | 2/4 | R$ 1,950 | R$ 121.24 | 6 |
| Phone | 2/4 | 1/2 | R$ 1,200 | R$ 197.26 | 10 |

Phone wins on cash per hour, but on **a single contract**. Email brings in more cash and pays sooner. With 15 companies in different segments, the honest answer is to keep testing with comparable offers, not to pick a winner.

The results tab draws every company from first contact to payment. Drag the observation window and the cash per hour of each channel is recomputed with the same rules as the SQL.

[![Timeline of fictional companies from first contact to payment](linha-do-tempo.png)](https://balchuna.github.io/sales-intelligence/#resultados)

## The SQL problem inside it

One deal has many contacts, many quote revisions, many payments and many time entries. Joining them directly multiplies the money: two quote versions and three payments become six rows.

[`channels.sql`](sql/channels.sql) avoids that by reducing every relation to one row per deal before any join, and it also handles:

- **Immature cohorts.** A company contacted ten days ago has not had 30 days to pay, so it is left out instead of dragging its channel down.
- **First-touch attribution** with `row_number()`, so a company counts once.
- **Zero hours** gives a missing rate, not zero and not infinity.
- **Median in SQLite**, which has no median function, with window functions.

## Run it

Python 3.11 or newer. Standard library only, nothing to install.

```bash
python app.py --open          # editable local app on 127.0.0.1:8765
python -m unittest -v         # tests
python example.py             # rebuild the public example (fixed seed)
```

Tests cover revised quotes, partial payments, lost deals, repeated contact, zero hours, the observation window, duplicate imports, two people editing the same record, and reproduction of the public example. CI runs them on Linux and Windows.

CSV import, metric definitions and backup are in the [Portuguese README](README.pt-BR.md).

## Limits

- Single user, one deal per company, local only. It never sends messages.
- The database and exports are not encrypted.
- Channel differences are descriptive. Segment and offer are not controlled.

[MIT](LICENSE) for the code. Fonts in `docs/fonts` keep their own licences.
