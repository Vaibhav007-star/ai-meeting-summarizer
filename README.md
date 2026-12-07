# AI Meeting Summarizer

> Roadmap #37 (Advanced, Priority 4/5) — Multi-speaker dialogue & meeting summarizer over **15,550+ real SAMSum transcripts** from Kaggle (`nileshmalode1/samsum-dataset-text-summarization`), with TextRank graph centrality, action-item extraction, ROUGE-1/ROUGE-2 evaluation, and a **Three.js 3D Speaker Turn Trajectory**.

## Quickstart
```bash
pip install -r requirements.txt
python scripts/fetch_data.py
python -m src.summarizer
uvicorn app:app --host 127.0.0.1 --port 8014
```

## Run Tests
```bash
python -m pytest -v
```
