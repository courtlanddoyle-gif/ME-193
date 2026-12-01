"""
Train a tiny single-head attention model to predict the next stripe on a flag.

Same model as the ME193 "Tiny transformer" spreadsheet:
    h = E[word] + P[slot]                      (2 numbers per word)
    q = Wq h,  k = Wk h,  v = Wv h             (2x2 matrices)
    attention: (q . k) / sqrt(2), causal softmax (a word only sees itself and earlier words)
    c = sum(weight * v),  o = h + c            (residual connection)
    z = Wo o + b,  softmax -> next word        (8 outputs: 7 colors + END)

A flag is a sentence:  REGION stripe stripe stripe END
Each flag with L stripes gives L+1 training examples (predict every stripe, then END).

Usage:
    python train_flags.py                 # trains, writes flag_model.json
    python train_flags.py --out my.json --restarts 50 --steps 4000
"""
import argparse
import csv
import io
import json
import os
import urllib.request

import numpy as np

DATA_URL = "https://chrisbuerginrogers.github.io/ME193-Robotics/Public%20stuff/flags/flags.csv"
COLORS = ["red", "orange", "yellow", "green", "blue", "white", "black"]
OUTPUTS = COLORS + ["END"]                                  # 8 possible next words
VOCAB = OUTPUTS + ["EUROPE", "AFRICA", "ASIA", "AMERICAS"]  # 12 words in total
IDX = {w: i for i, w in enumerate(VOCAB)}
D = 2          # numbers per word
T = 6          # slots: region + up to 5 stripes


# ---------------------------------------------------------------- data
def load_flags(path):
    """Read flags.csv next to this script, or download it if it isn't there."""
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            text = f.read()
    else:
        print("Downloading", DATA_URL)
        text = urllib.request.urlopen(DATA_URL).read().decode("utf-8")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    flags = []
    for row in csv.DictReader(io.StringIO(text)):
        stripes = [s.strip().lower() for s in row["real_stripes"].split(";")]
        flags.append((row["region"].strip().upper(), stripes))
    return flags


def build_batch(flags):
    """tokens[b,t] = input word, targets[b,t] = word to predict, mask[b,t] = 1 if real example."""
    B = len(flags)
    tokens = np.zeros((B, T), dtype=int)
    targets = np.zeros((B, T), dtype=int)
    mask = np.zeros((B, T))
    for b, (region, stripes) in enumerate(flags):
        seq = [region] + stripes + ["END"]
        assert len(seq) - 1 <= T, f"flag too long: {seq}"
        for t in range(len(seq) - 1):
            tokens[b, t] = IDX[seq[t]]
            targets[b, t] = IDX[seq[t + 1]]
            mask[b, t] = 1.0
    return tokens, targets, mask


# ---------------------------------------------------------------- model
def init_params(rng):
    return {
        "emb": rng.normal(0, 1.0, (len(VOCAB), D)),
        "pos": rng.normal(0, 1.0, (T, D)),
        "Wq": rng.normal(0, 0.7, (D, D)),
        "Wk": rng.normal(0, 0.7, (D, D)),
        "Wv": rng.normal(0, 0.7, (D, D)),
        "Wo": rng.normal(0, 0.7, (len(OUTPUTS), D)),
        "bo": np.zeros(len(OUTPUTS)),
    }


CAUSAL = np.triu(np.ones((T, T), dtype=bool), k=1)  # True where key comes after query


def forward(p, tokens):
    h = p["emb"][tokens] + p["pos"][None, :, :]           # (B,T,D)
    q = h @ p["Wq"].T                                      # q = Wq h
    k = h @ p["Wk"].T
    v = h @ p["Wv"].T
    S = (q @ k.transpose(0, 2, 1)) / np.sqrt(D)            # S[b,query,key]
    S = np.where(CAUSAL[None], -1e9, S)
    S = S - S.max(-1, keepdims=True)
    A = np.exp(S)
    A /= A.sum(-1, keepdims=True)                          # softmax over keys
    c = A @ v
    o = h + c
    z = o @ p["Wo"].T + p["bo"]                            # z = Wo o + b
    zs = z - z.max(-1, keepdims=True)
    probs = np.exp(zs)
    probs /= probs.sum(-1, keepdims=True)
    return probs, (h, q, k, v, A, o)


def loss_and_grads(p, tokens, targets, mask):
    probs, (h, q, k, v, A, o) = forward(p, tokens)
    N = mask.sum()
    tgt = np.where(mask > 0, targets, 0)
    picked = np.take_along_axis(probs, tgt[..., None], -1)[..., 0]
    loss = -(np.log(picked + 1e-12) * mask).sum() / N

    dz = probs.copy()
    np.put_along_axis(dz, tgt[..., None], np.take_along_axis(dz, tgt[..., None], -1) - 1, -1)
    dz *= mask[..., None] / N
    g = {}
    g["Wo"] = np.einsum("bti,btj->ij", dz, o)
    g["bo"] = dz.sum((0, 1))
    do = dz @ p["Wo"]
    dh = do.copy()
    dc = do
    dA = dc @ v.transpose(0, 2, 1)
    dv = A.transpose(0, 2, 1) @ dc
    dS = A * (dA - (dA * A).sum(-1, keepdims=True)) / np.sqrt(D)
    dq = dS @ k
    dk = dS.transpose(0, 2, 1) @ q
    for name, d in (("Wq", dq), ("Wk", dk), ("Wv", dv)):
        g[name] = np.einsum("bti,btj->ij", d, h)
        dh += d @ p[name]
    g["emb"] = np.zeros_like(p["emb"])
    np.add.at(g["emb"], tokens, dh)
    g["pos"] = dh.sum(0)
    return loss, g


def evaluate(p, tokens, targets, mask):
    probs, _ = forward(p, tokens)
    N = mask.sum()
    tgt = np.where(mask > 0, targets, 0)
    picked = np.take_along_axis(probs, tgt[..., None], -1)[..., 0]
    loss = -(np.log(picked + 1e-12) * mask).sum() / N
    acc = ((probs.argmax(-1) == tgt) * mask).sum() / N
    return float(loss), float(acc)


def train_once(seed, data, steps, lr):
    """Full-batch Adam from one random start."""
    rng = np.random.default_rng(seed)
    p = init_params(rng)
    m = {n: np.zeros_like(x) for n, x in p.items()}
    s = {n: np.zeros_like(x) for n, x in p.items()}
    b1, b2 = 0.9, 0.999
    for step in range(1, steps + 1):
        _, g = loss_and_grads(p, *data)
        for n in p:
            m[n] = b1 * m[n] + (1 - b1) * g[n]
            s[n] = b2 * s[n] + (1 - b2) * g[n] ** 2
            p[n] -= lr * (m[n] / (1 - b1 ** step)) / (np.sqrt(s[n] / (1 - b2 ** step)) + 1e-8)
    return p


def grad_check(data):
    """Compare the hand-written gradients to numerical ones (sanity test)."""
    p = init_params(np.random.default_rng(0))
    _, g = loss_and_grads(p, *data)
    worst = 0.0
    for n in p:
        for i in np.ndindex(p[n].shape):
            old = p[n][i]
            p[n][i] = old + 1e-5
            lp, _ = loss_and_grads(p, *data)
            p[n][i] = old - 1e-5
            lm, _ = loss_and_grads(p, *data)
            p[n][i] = old
            worst = max(worst, abs((lp - lm) / 2e-5 - g[n][i]))
    return worst


# ---------------------------------------------------------------- main
def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(here, "flags.csv"))
    ap.add_argument("--out", default=os.path.join(here, "flag_model.json"))
    ap.add_argument("--restarts", type=int, default=40, help="random starts; best one is kept")
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--lr", type=float, default=0.05)
    args = ap.parse_args()

    flags = load_flags(args.data)
    data = build_batch(flags)
    n_examples = int(data[2].sum())
    print(f"{len(flags)} flags -> {n_examples} training examples")
    print(f"gradient check (max error): {grad_check(data):.2e}")

    best = None
    for seed in range(args.restarts):
        p = train_once(seed, data, args.steps, args.lr)
        rounded = {n: np.round(x, 1) + 0.0 for n, x in p.items()}  # +0.0 turns -0.0 into 0.0
        loss, acc = evaluate(rounded, *data)  # score the 1-decimal weights we actually save
        print(f"  start {seed:2d}: loss {loss:.3f}  acc {acc:.3f}")
        if best is None or loss < best[0]:
            best = (loss, acc, rounded, evaluate(p, *data))

    loss, acc, p, (full_loss, full_acc) = best
    n_params = sum(x.size for x in p.values())
    model = {
        "vocab": VOCAB,
        "emb": p["emb"].tolist(),
        "pos": p["pos"].tolist(),
        "Wq": p["Wq"].tolist(),
        "Wk": p["Wk"].tolist(),
        "Wv": p["Wv"].tolist(),
        "Wo": p["Wo"].tolist(),
        "bo": p["bo"].tolist(),
        "params": int(n_params),
        "acc": round(acc, 3),
        "loss": round(loss, 3),
        "examples": n_examples,
    }
    with open(args.out, "w") as f:
        # one matrix per line, same layout as the class JSON
        f.write("{" + ", \n".join(f'"{k}": {json.dumps(v)}' for k, v in model.items()) + "}\n")
    print(f"\nBest model: loss {loss:.3f}, top-1 accuracy {acc:.3f} "
          f"(before rounding to 1 decimal: loss {full_loss:.3f}, acc {full_acc:.3f})")
    print("Saved", args.out)


if __name__ == "__main__":
    main()
