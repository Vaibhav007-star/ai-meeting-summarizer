"""Multi-speaker dialogue summarizer, action-item miner, and ROUGE evaluator."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ACTION_RE = re.compile(
    r"\b(i'll|i will|we'll|we will|let's|please|need to|going to|send|schedule|meet|deadline|confirm|check|call|prepare|finish)\b",
    re.IGNORECASE,
)


def parse_turns(dialogue: str) -> list[dict[str, Any]]:
    turns = []
    for idx, line in enumerate(str(dialogue).splitlines()):
        line = line.strip()
        if not line:
            continue
        if ":" in line:
            spk, utt = line.split(":", 1)
            turns.append({"idx": idx, "speaker": spk.strip()[:28], "text": utt.strip()})
        else:
            turns.append({"idx": idx, "speaker": "Participant", "text": line})
    return turns


def summarize_dialogue(dialogue: str, top_n: int = 3) -> dict[str, Any]:
    turns = parse_turns(dialogue)
    if not turns:
        return {"summary": "", "action_items": [], "turns": [], "speakers": []}

    texts = [t["text"] for t in turns]
    if len(texts) == 1:
        scores = np.array([1.0])
    else:
        vec = TfidfVectorizer(stop_words="english")
        try:
            mat = vec.fit_transform(texts)
            sim = cosine_similarity(mat)
            np.fill_diagonal(sim, 0.0)
            scores = sim.sum(axis=1) + 0.15
        except ValueError:
            scores = np.ones(len(texts))

    max_s = float(scores.max()) if len(scores) else 1.0
    norm_scores = scores / max(max_s, 1e-6)

    top_idx = sorted(np.argsort(norm_scores)[-min(top_n, len(turns)):].tolist())
    summary_sents = [f"{turns[i]['speaker']}: {turns[i]['text']}" for i in top_idx]

    actions = []
    for t in turns:
        if ACTION_RE.search(t["text"]) and len(t["text"].split()) >= 4:
            actions.append({"speaker": t["speaker"], "item": t["text"]})

    speakers = sorted({t["speaker"] for t in turns})
    spk_idx = {s: i for i, s in enumerate(speakers)}
    enriched_turns = []
    for i, t in enumerate(turns):
        x = (i / max(len(turns) - 1, 1) - 0.5) * 4.5
        y = float(norm_scores[i]) * 2.5
        z = (spk_idx[t["speaker"]] - (len(speakers) - 1) / 2.0) * 0.9
        enriched_turns.append(
            {
                **t,
                "centrality": round(float(norm_scores[i]), 3),
                "is_key": i in top_idx,
                "xyz": [round(x, 3), round(y, 3), round(z, 3)],
            }
        )

    return {
        "summary": " ".join(summary_sents),
        "action_items": actions[:6],
        "speakers": speakers,
        "turns": enriched_turns,
    }


def _rouge_n(pred: str, ref: str, n: int = 1) -> float:
    p_toks = re.findall(r"[a-z0-9]+", pred.lower())
    r_toks = re.findall(r"[a-z0-9]+", ref.lower())
    if len(p_toks) < n or len(r_toks) < n:
        return 0.0
    p_ng = Counter(tuple(p_toks[i : i + n]) for i in range(len(p_toks) - n + 1))
    r_ng = Counter(tuple(r_toks[i : i + n]) for i in range(len(r_toks) - n + 1))
    overlap = sum((p_ng & r_ng).values())
    if overlap == 0:
        return 0.0
    prec = overlap / sum(p_ng.values())
    rec = overlap / sum(r_ng.values())
    return 2 * prec * rec / (prec + rec)


def build_samsum_eval(project_root: Path) -> dict[str, Any]:
    raw_dir = project_root / "data" / "raw" / "samsum"
    proc_dir = project_root / "data" / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)

    test_df = pd.read_csv(raw_dir / "samsum-test.csv").dropna(subset=["dialogue", "summary"]).reset_index(drop=True)
    train_df = pd.read_csv(raw_dir / "samsum-train.csv").dropna(subset=["dialogue", "summary"])

    r1_scores, r2_scores, turn_counts = [], [], []
    samples_out = []

    for idx, row in enumerate(test_df.itertuples(index=False)):
        res = summarize_dialogue(row.dialogue, top_n=2)
        r1 = _rouge_n(res["summary"], row.summary, n=1)
        r2 = _rouge_n(res["summary"], row.summary, n=2)
        r1_scores.append(r1)
        r2_scores.append(r2)
        turn_counts.append(len(res["turns"]))

        if idx < 120:
            samples_out.append(
                {
                    "id": str(row.id),
                    "dialogue": str(row.dialogue),
                    "ground_truth": str(row.summary),
                    "predicted": res["summary"],
                    "rouge1": round(r1, 4),
                    "rouge2": round(r2, 4),
                    "num_turns": len(res["turns"]),
                    "speakers": res["speakers"],
                    "action_items": res["action_items"],
                    "turns": res["turns"],
                }
            )

    (proc_dir / "samples.json").write_text(json.dumps(samples_out, indent=2, ensure_ascii=False), encoding="utf-8")

    metrics = {
        "train_dialogues": int(len(train_df)),
        "test_dialogues": int(len(test_df)),
        "avg_turns_per_meeting": round(float(np.mean(turn_counts)), 1),
        "rouge1_f1": round(float(np.mean(r1_scores)), 4),
        "rouge2_f1": round(float(np.mean(r2_scores)), 4),
    }
    (proc_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    print(json.dumps(build_samsum_eval(root), indent=2))
