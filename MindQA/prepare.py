"""Rebuild the synthetic corpus and train a sparse vector index locally."""
from pathlib import Path
import hashlib
import itertools
import json
import re
import unicodedata

import numpy as np
from scipy.sparse import save_npz
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parent
DATA, CACHE = ROOT / "data", ROOT / "cache"


def lines(filename):
    for line in (DATA / filename).read_text(encoding="utf8").splitlines():
        if line.strip():
            yield [unicodedata.normalize("NFC", t.strip()) for t in line.split("|")]


def sources():
    return {k: dict(org=org, title=title, url=url) for k, org, title, url in lines("sources.txt")}


def cards():
    result = {}
    src = sources()
    for key, title, first, second, body, aliases in lines("cards.txt"):
        assert key not in result and key[0] in src and len(body) > 20
        result[key] = dict(id=key, title=title, queries=[first, second],
                           body=body, aliases=aliases.split(), src=key[0])
    return result


def clean(text):
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]", "", unicodedata.normalize("NFKC", text).lower())


def examples(records):
    for item in records:
        for q in item["queries"]:
            yield q + "？", [item]
    # Two independent subquestions, joined only within a topic or with a
    # general self-care / access-to-care question. No causal inference.
    groups = ["DABOPEI", "ASLQR", "SYWFG", "TDHCF", "YWCS"]
    for a, b in itertools.combinations(records, 2):
        x, y = a["src"], b["src"]
        if not (x in "CHT" or y in "CHT" or any(x in g and y in g for g in groups)):
            continue
        for i, j in itertools.product(range(2), repeat=2):
            left, right = (b, a) if i != j else (a, b)
            u, v = a["queries"][i], b["queries"][j]
            if left is b:
                u, v = v, u
            join = ["？另外，", "？我也想了解，", "？还有，", "？再请教一下，"][2*i+j]
            yield u + join + v + "？", [left, right]


def vectorizer(vocabulary=None):
    return TfidfVectorizer(analyzer="char", ngram_range=(1, 3), sublinear_tf=True,
                           vocabulary=vocabulary, dtype=np.float32, preprocessor=clean)


def dump(obj, path):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")


def fingerprint():
    return hashlib.sha256(b"".join((DATA / f).read_bytes() for f in
                          ("cards.txt", "sources.txt")) + Path(__file__).read_bytes()).hexdigest()


def build():
    CACHE.mkdir(exist_ok=True)
    docs = list(cards().values())
    seen, answer_sets, rows, chunks = set(), set(), [], {}
    with (DATA / "qa.jsonl").open("w", encoding="utf8", newline="\n") as out:
        for q, evidence in examples(docs):
            key = clean(q)
            if len(key) < 4 or key in seen:
                continue
            seen.add(key)
            ids = [d["id"] for d in evidence]
            answer_sets.add(tuple(sorted(ids)))
            row = dict(id=f"QA{len(seen):05}", question=q,
                       answer="\n".join(d["body"] for d in evidence), evidence=ids)
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            rows.append(q + row["answer"])
            for chunk_id, body in zip(ids, row["answer"].splitlines(), strict=True):
                if chunk_id in chunks:
                    assert chunks[chunk_id] == body
                chunks[chunk_id] = body
    assert len(rows) >= 5000 and len(chunks) == len(docs)
    tf = vectorizer()
    full = tf.fit_transform(rows)
    save_npz(CACHE / "qa.npz", full)
    passages = [d["title"] + " " + " ".join(d["queries"]) + " " + chunks[d["id"]] for d in docs]
    save_npz(CACHE / "chunks.npz", tf.transform(passages))
    dump({k: int(v) for k, v in tf.vocabulary_.items()}, CACHE / "vocab.json")
    np.save(CACHE / "idf.npy", tf.idf_)
    info = dict(sources=len(sources()), cards=len(docs), qa=len(seen), single=2*len(docs),
                evidence_sets=len(answer_sets), dimensions=full.shape[1], fingerprint=fingerprint(),
                sha256=hashlib.sha256((DATA / "qa.jsonl").read_bytes()).hexdigest())
    dump(info, DATA / "stats.json")
    print(info)


if __name__ == "__main__":
    build()
