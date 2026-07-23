import requests
from bs4 import BeautifulSoup
import re
from math import sqrt


def extract_text_from_url(url, max_paragraphs=8):
    try:
        from http_utils import get as http_get
        r = http_get(url, headers={'User-Agent': 'kpop-site-summarizer/1.0'}, timeout=8)
        if r.status_code != 200:
            return ''
        soup = BeautifulSoup(r.content, 'html.parser')
        paras = []
        for p in soup.find_all('p'):
            text = p.get_text(separator=' ', strip=True)
            if text and len(text) > 20:
                paras.append(text)
            if len(paras) >= max_paragraphs:
                break
        return '\n\n'.join(paras)
    except Exception:
        return ''


def sentence_tokenize(text):
    # Split on sentence-ending punctuation and newlines. Works reasonably across languages.
    parts = re.split(r'(?<=[。\.\!\?\!\?])\s+|\n+', text)
    sentences = [p.strip() for p in parts if p and len(p.strip()) > 20]
    return sentences


def char_ngrams(s, n=3):
    s = re.sub(r"\s+", " ", s)
    s = s.strip()
    if len(s) <= n:
        return {s}
    return {s[i:i+n] for i in range(len(s)-n+1)}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


def textrank_summary(text, max_chars=300, ngram=3, damping=0.85, iterations=40):
    sentences = sentence_tokenize(text)
    if not sentences:
        return ''
    if len(sentences) == 1:
        return sentences[0][:max_chars]

    n = len(sentences)
    ngrams = [char_ngrams(s, n=ngram) for s in sentences]

    # similarity matrix
    sim = [[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            sim[i][j] = jaccard(ngrams[i], ngrams[j])

    # pagerank-like scores
    scores = [1.0 / n] * n
    for _ in range(iterations):
        new_scores = [ (1.0 - damping) / n ] * n
        for i in range(n):
            denom = sum(sim[i])
            if denom <= 0:
                continue
            for j in range(n):
                if sim[i][j] > 0:
                    new_scores[j] += damping * (scores[i] * sim[i][j] / denom)
        scores = new_scores

    # compute keyword (tf-idf over sentences) weights to boost relevance
    # build term frequencies
    def tokenize_words(s):
        s = re.sub(r"[^\w가-힣]+", " ", s)
        words = [w for w in s.split() if len(w) > 1]
        return words

    docs = [tokenize_words(s.lower()) for s in sentences]
    # term freq per sentence
    tf = []
    df = {}
    for doc in docs:
        freqs = {}
        for w in doc:
            freqs[w] = freqs.get(w, 0) + 1
        tf.append(freqs)
        for w in set(doc):
            df[w] = df.get(w, 0) + 1

    import math
    idf = {w: math.log((n+1)/(df[w]+1)) + 1 for w in df}

    kw_scores = [0.0]*n
    for i, freqs in enumerate(tf):
        sscore = 0.0
        for w, f in freqs.items():
            sscore += f * idf.get(w, 0.0)
        kw_scores[i] = sscore

    # combine PageRank scores and keyword scores
    # normalize
    def normalize(arr):
        mx = max(arr) if arr else 1.0
        if mx == 0:
            return [0.0]*len(arr)
        return [float(x)/mx for x in arr]

    norm_pr = normalize(scores)
    norm_kw = normalize(kw_scores)
    combined = [0.6*pr + 0.4*kw for pr, kw in zip(norm_pr, norm_kw)]

    # MMR selection to reduce redundancy
    lambda_param = 0.7
    selected_idxs = []
    remaining = set(range(n))
    # precompute similarity between sentences (using jaccard of ngrams)
    sim_matrix = [[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i==j: continue
            sim_matrix[i][j] = jaccard(ngrams[i], ngrams[j])

    # select until char limit or no remaining
    total_chars = 0
    while remaining and total_chars < max_chars:
        # compute MMR score for each candidate
        best = None
        best_score = None
        for i in list(remaining):
            relevance = combined[i]
            redundancy = 0.0
            if selected_idxs:
                redundancy = max(sim_matrix[i][j] for j in selected_idxs)
            mmr = lambda_param * relevance - (1 - lambda_param) * redundancy
            if best is None or mmr > best_score:
                best = i
                best_score = mmr
        if best is None:
            break
        s = sentences[best]
        if total_chars + len(s) > max_chars and selected_idxs:
            break
        selected_idxs.append(best)
        total_chars += len(s)
        remaining.remove(best)

    if not selected_idxs:
        return sentences[0][:max_chars]

    # preserve original order
    selected_sorted = sorted(selected_idxs)
    ordered = [sentences[i] for i in selected_sorted]
    summary = ' '.join(ordered)
    return summary[:max_chars]


def summarize_url(url, max_chars=300):
    text = extract_text_from_url(url)
    if not text:
        return ''
    # prefer TextRank-like summary
    try:
        return textrank_summary(text, max_chars=max_chars)
    except Exception:
        # fallback simple
        parts = sentence_tokenize(text)
        return (parts[0] if parts else '')[:max_chars]


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print('Usage: python summarizer.py <url>')
        sys.exit(1)
    print(summarize_url(sys.argv[1]))
