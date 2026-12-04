# Sources

The assistant answers only from these four public WHO documents. The PDFs are
not committed; `uv run python scripts/fetch_sources.py` downloads them into this
folder and checks each SHA-256.

All four were accessed on **2026-12-04** from WHO IRIS (iris.who.int).

| doc id | Title | Publisher, year | IRIS record | PDF download | Licence |
|---|---|---|---|---|---|
| `who-pen-2020` | WHO package of essential noncommunicable (PEN) disease interventions for primary health care | World Health Organization, 2020 (published 2020-09-08) | https://iris.who.int/handle/10665/334186 | https://iris.who.int/bitstreams/b9f09202-a320-4c07-ba2c-afe0d1186339/download | CC BY-NC-SA 3.0 IGO |
| `hearts-d-2020` | HEARTS D: diagnosis and management of type 2 diabetes | World Health Organization, 2020 (published 2020-04-08) | https://iris.who.int/handle/10665/331710 | https://iris.who.int/bitstreams/2a0b4f68-7155-4ad1-b543-945791e31830/download | CC BY-NC-SA 3.0 IGO |
| `hearts-protocols-2018` | HEARTS technical package for cardiovascular disease management in primary health care: evidence-based treatment protocols | World Health Organization, 2018 (published 2018-03-05) | https://iris.who.int/handle/10665/260421 | https://iris.who.int/bitstreams/21769583-367d-47f8-b1a3-4e1abc4a9639/download | CC BY-NC-SA 3.0 IGO |
| `hearts-lifestyle-2018` | HEARTS technical package for cardiovascular disease management in primary health care: healthy-lifestyle counselling | World Health Organization, 2018 (published 2018-03-05) | https://iris.who.int/handle/10665/260422 | https://iris.who.int/bitstreams/0c21ba41-60db-4592-a97c-60a8b62033eb/download | CC BY-NC-SA 3.0 IGO |

## Licence terms

CC BY-NC-SA 3.0 IGO (https://creativecommons.org/licenses/by-nc-sa/3.0/igo/):
reuse is allowed for **non-commercial** purposes, with **attribution** to WHO,
and adaptations must be shared under the same licence. WHO does not endorse
this project. Under the licence, this project:

- credits WHO and links each source above;
- quotes short passages only inside answers, always with document and page;
- is a non-commercial portfolio demonstration;
- does not redistribute the PDFs or the derived index in git.

Page numbers used in citations and in `evals/questions.jsonl` are **PDF page
numbers** (1 = first page of the file), not the printed page labels.

## Why these four

They are the WHO materials written for primary care teams on hypertension and
type 2 diabetes. WHO's 2021 *Guideline for the pharmacological treatment of
hypertension in adults* was left out on purpose: it is about drug regimens, and
this assistant must not give dosing advice.
