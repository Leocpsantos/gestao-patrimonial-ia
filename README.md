# Asset Management Dashboard with AI

[![tests](https://github.com/Leocpsantos/gestao-patrimonial-ia/actions/workflows/tests.yml/badge.svg)](https://github.com/Leocpsantos/gestao-patrimonial-ia/actions/workflows/tests.yml)

**Live dashboard:** https://leocpsantos.github.io/gestao-patrimonial-ia/

A fixed-asset control panel built on a realistic, fictional inventory of 1,500 assets. It computes straight-line depreciation, flags assets that should be replaced or written off, and ends with an executive summary written by Google Gemini from the aggregated numbers.

I worked as an asset manager (Gerente de Patrimônio). This project automates the questions I used to answer by hand in spreadsheets: how much is each department's equipment worth today, what is fully depreciated but still in use, and why things get written off.

![Dashboard](assets/dashboard-desktop.png)

## The problem

Asset inventories usually live in spreadsheets. They show what was bought and for how much, but not the current book value, which assets are past their useful life, or where write-offs are growing. Producing that view for management means a lot of manual work every month.

## What it does

1. **Generates the data:** `src/generate_data.py` creates a seeded (reproducible) inventory with asset tags, categories, departments, eight units in five Brazilian states, acquisition dates and values, condition, and write-offs with their reasons. It is stored in SQLite.
2. **Analyzes it with SQL and pandas:** the queries in `sql/` filter and group the data. `src/analysis.py` calculates monthly straight-line depreciation, using the useful lives set by the Receita Federal: 5 years for computers and vehicles, 10 for furniture and machines.
3. **Writes an AI summary:** `src/ai_summary.py` sends only aggregated metrics to Gemini, never the whole table. It asks for JSON with a summary in Portuguese and English, findings and recommendations. The response is validated before it is saved.
4. **Shows a dashboard:** a static page in `docs/` (HTML, CSS, JavaScript and Chart.js) served by GitHub Pages. It has KPI cards, four charts, a filterable table of critical assets, and the AI summary clearly labeled as AI-generated.

| Key numbers (fictional data, reference date 2026-11-27) | |
|---|---|
| Assets in use | 1,225 (44 under maintenance) |
| Acquisition value / book value | R$ 13.3M / R$ 5.7M (56.8% depreciated) |
| Fully depreciated but still in use | 223 |
| Write-offs in 2026 | 53 |

## Stack

Python 3.12 · SQLite · SQL · pandas · Google Gemini API (`google-genai`) · pytest · HTML/CSS/JavaScript · Chart.js · GitHub Pages

## How to run

```bash
git clone https://github.com/Leocpsantos/gestao-patrimonial-ia.git
cd gestao-patrimonial-ia
pip install -r requirements.txt

python run.py                      # data -> SQLite -> metrics -> docs/data.json
python -m http.server 8000 -d docs # open http://localhost:8000
python -m pytest -q                # 22 tests, none of them call the API
```

For the AI summary, create a free key at [Google AI Studio](https://aistudio.google.com/apikey), copy `.env.example` to `.env`, fill in `GEMINI_API_KEY` and run `python run.py` again. Without a key the pipeline still runs and keeps the last summary. The `.env` file is git-ignored.

## Project structure

```
src/generate_data.py   fictional inventory + SQLite writer
src/depreciation.py    straight-line depreciation (tested)
sql/                   analysis queries
src/analysis.py        metrics for the dashboard
src/ai_summary.py      prompt, Gemini call, response validation
run.py                 runs the whole pipeline
docs/                  the dashboard (GitHub Pages)
tests/                 pytest suite
```

---

## Em português

**Problema:** o controle patrimonial costuma ficar em planilhas que mostram o que foi comprado, mas não o valor contábil atual, os bens que já passaram da vida útil nem onde as baixas estão crescendo.

**Solução:** um painel feito sobre um inventário fictício de 1.500 bens. Ele calcula a depreciação linear pelas taxas da Receita Federal, lista os ativos críticos (totalmente depreciados ou em mau estado) e traz um resumo executivo escrito pelo Google Gemini a partir dos números agregados. Juntei aqui a minha experiência como Gerente de Patrimônio com Python, SQL e IA.

**Stack:** Python, SQLite, SQL, pandas, API do Google Gemini, pytest, HTML/CSS/JavaScript, Chart.js e GitHub Pages.

**Como rodar:** `pip install -r requirements.txt` e depois `python run.py`. Para gerar o resumo por IA, coloque a sua chave gratuita do Gemini no arquivo `.env`.

**Painel online:** https://leocpsantos.github.io/gestao-patrimonial-ia/

---

Leonardo Santos · [LinkedIn](https://www.linkedin.com/in/leonardo-santos-ia) · [GitHub](https://github.com/Leocpsantos)

All data is fictional. MIT License.
