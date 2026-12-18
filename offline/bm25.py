"""A small BM25 index over sentences. No outside libraries needed."""

import math
import re
from collections import Counter, defaultdict

STOP = set("""a an the of in on at to for from by with and or is was are were be
been being it its as that this these those he she they his her their which who
whom also not no has have had do does did but if then than so such into about""".split())


def tokenize(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


class BM25:
    def __init__(self, docs, k1=1.2, b=0.75):
        """docs: list of strings. Scores come back as indexes into this list."""
        self.k1, self.b = k1, b
        self.lengths = []
        self.postings = defaultdict(list)  # term -> [(doc index, term count)]
        for i, text in enumerate(docs):
            counts = Counter(tokenize(text))
            self.lengths.append(sum(counts.values()))
            for term, n in counts.items():
                self.postings[term].append((i, n))
        self.n = len(docs)
        self.avg_len = sum(self.lengths) / max(self.n, 1)
        self.idf = {t: math.log(1 + (self.n - len(p) + 0.5) / (len(p) + 0.5))
                    for t, p in self.postings.items()}

    def search(self, query, top=40):
        scores = defaultdict(float)
        for term in set(tokenize(query)):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i, tf in self.postings[term]:
                norm = tf + self.k1 * (1 - self.b + self.b * self.lengths[i] / self.avg_len)
                scores[i] += idf * tf * (self.k1 + 1) / norm
        return sorted(scores.items(), key=lambda kv: -kv[1])[:top]
