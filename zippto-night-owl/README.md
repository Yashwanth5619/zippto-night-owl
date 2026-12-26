# Zippto Night Owl: are late-night orders making or losing money?

**Losing:** Rs -21.52 per night order since launch (Rs +48.71 before night store cost).

| Deliverable | Link |
|---|---|
| Report | [docs/Zippto_Night_Owl_report.pdf](docs/Zippto_Night_Owl_report.pdf) |
| CFO memo (1 page) | [docs/CFO_memo.pdf](docs/CFO_memo.pdf) |
| Answer table with queries | [docs/answer_table.md](docs/answer_table.md) |
| Live dashboard | https://zippto-night-owl-b56wsmd6lanp9yyd9naxxt.streamlit.app/ |

## Run it
1. Unzip the competition dataset into `data/raw/` (raw files are not committed).
2. `pip install -r requirements.txt matplotlib`
3. `python run.py && python experiment.py && python scenarios.py && python make_docs.py`
4. `streamlit run app.py` (works without step 1-3, using the committed cleaned data).

## Files
`sql/` cleaning and 12 queries (DuckDB) · `experiment.py` experiment, forecast · `scenarios.py` adjusted estimates and options · `app.py` dashboard
