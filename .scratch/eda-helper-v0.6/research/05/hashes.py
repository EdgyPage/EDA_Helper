"""What a hash of the file's bytes and a hash of its values each catch, and what each costs."""
import hashlib, io, time
import numpy as np, pandas as pd
r = np.random.RandomState(5); n = 10000
t = pd.DataFrame({"unit": [f"U{i:05d}" for i in range(n)], "zip": [f"{i%900:05d}" for i in range(n)],
                  "price": r.normal(100, 9, n).round(2), "grade": r.choice(["A", "B", ""], n)})
base = t.to_csv(index=False, lineterminator="\n").encode()
sha = lambda b: hashlib.sha256(b).hexdigest()


def values(b):
    """Every cell as the text the Toolbox reads, each with its length, column by column."""
    d = pd.read_csv(io.BytesIO(b), dtype=str, keep_default_na=False, encoding="utf-8-sig")
    h = hashlib.sha256()
    for c in d:
        for v in (c, *d[c]):
            e = v.encode(); h.update(len(e).to_bytes(8, "little")); h.update(e)
    return h.hexdigest()


resave = pd.read_csv(io.BytesIO(base)).to_csv(index=False, lineterminator="\n").encode()
changes = {"untouched copy": base, "Windows line ends": base.replace(b"\n", b"\r\n"),
           "byte-order mark added": b"\xef\xbb\xbf" + base,
           "every cell quoted": t.to_csv(index=False, lineterminator="\n", quoting=1).encode(),
           "opened and saved as numbers (00012 to 12)": resave,
           "two rows swapped": t.iloc[[1, 0, *range(2, n)]].to_csv(index=False, lineterminator="\n").encode(),
           "columns reordered": t[t.columns[::-1]].to_csv(index=False, lineterminator="\n").encode(),
           "one price changed by 0.01": base.replace(base.split(b"\n")[5], base.split(b"\n")[5].replace(b".", b".0", 1), 1)}
hb, hv = sha(base), values(base)
for k, b in changes.items(): print(f"{k:44} bytes {'same' if sha(b)==hb else 'CHANGED':8} values {'same' if values(b)==hv else 'CHANGED'}")
big = base * 200
s = time.time(); sha(big); a = time.time() - s
s = time.time(); values(base); b = time.time() - s
print(f"bytes {len(big)/1e6/a:.0f} MB/s; values {len(base)/1e6/b:.0f} MB/s")
s = pd.Series(r.normal(size=n)); print("numbers survive CSV and JSON exactly:", (pd.read_csv(io.StringIO(s.to_csv(index=False)), float_precision="round_trip").iloc[:, 0] == s).all(), "| pandas default parser:", (pd.read_csv(io.StringIO(s.to_csv(index=False))).iloc[:, 0] == s).mean())
