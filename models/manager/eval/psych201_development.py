"""History-only log loss on public Psych-201 training data. CPU, aggregate output."""
from collections import Counter, defaultdict
import hashlib
import io
import json
import math
import re
import subprocess
import unicodedata

SOURCE = "https://huggingface.co/datasets/marcelbinz/"
ORIGINAL = SOURCE + "Psych-101/resolve/611565c66395e2787cd7e3305149bb75dc138024/prompts_training.jsonl"
DISCRETE = SOURCE + "Psych-201-discrete/resolve/060062064d00766ea0b5666c73268329d0f556b6/data/"
TOK = "https://huggingface.co/cmu-lti/osim-8b-mid/resolve/af9ef0347ede45b6ce0cfcf3851ea37da861bb13/tokenizer.json"
CHECKSUMS = (
    "d3d93a7372918207fc7c395b3a9cac90d8fe7425dcb29c2b1fe8be6f8ced3284",
    "511fa513d29677a16826973a4dcac4e77a3b36c94a0c6a57bee1a1cad984da89",
    "a295d4dc8fe708920dcf5db76d4117cf7954d6f932b89b5aa2c5593514313560",
    "0b91f17e5aa665b19defa7e8c285b51b65af42b3ee6b0fcecb137be69b245183",
)
SPAN = re.compile(r"<<(.*?)>>", re.DOTALL)


def study(label):
    folder = unicodedata.normalize("NFKC", label).replace("\\", "/").split("/")[0].strip().casefold()
    paper = re.match(r"\D+(?:19|20)\d\d", folder)
    return paper[0] if paper else folder


def identity(text):
    words = SPAN.sub(" [choice] ", text).casefold().split()
    return hashlib.sha256(" ".join(words).encode()).digest()


def probabilities(ids, selected, vocab_size=151936):
    """Two normalized distributions. The input position at t is revealed after predicting it."""
    seen, answers = Counter(), []
    histogram = Counter()
    for t, (value, take) in enumerate(zip(ids, selected, strict=True)):
        if not 0 <= value < vocab_size:
            raise ValueError("invalid vocabulary")
        if take:
            if t:
                context = (seen[value] + 1 / vocab_size) / (1 + t)
                last = (int(answers[-1] == value) + context) * .5 if answers else context
                yield last, (context + histogram[value]) / (len(answers) + 1)
            answers.append(value)
            histogram[value] += 1
        seen[value] += 1


def download(url, expected):
    raw = subprocess.check_output(["curl", "-qfLsS", "--max-time", "180", url])
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("unexpected file")
    return raw


def selection():
    import pyarrow.parquet as pq

    excluded = set()
    digest = hashlib.sha256()
    with subprocess.Popen(["curl", "-qfLsS", "--max-time", "300", ORIGINAL], stdout=subprocess.PIPE) as p:
        for line in p.stdout:
            excluded.add(study(json.loads(line)["experiment"]))
            digest.update(line)
        if p.wait() or digest.hexdigest() != "7a370a94084acd6f73f20d6559214683cfadcab8a1f69e369df285ba75ccef01":
            raise ValueError("unexpected original")

    flags = ["is_psych101", "is_psych101_test", "in_eval"]
    counts = defaultdict(Counter)
    pool = defaultdict(dict)
    for i, checksum in enumerate(CHECKSUMS):
        data = download(DISCRETE + f"train-{i:05}-of-00004.parquet", checksum)
        with pq.ParquetFile(io.BytesIO(data)) as src:
            for batch in src.iter_batches(64, columns=["study", "text", *flags], use_threads=False):
                for record in batch.to_pylist():
                    key = study(record["study"])
                    if any(record[f] is not False for f in flags):
                        excluded.add(key)
                    elif key not in excluded:
                        token = identity(record["text"])
                        counts[key][token] += 1
                        pool[key][token] = record["text"]
                        if len(pool[key]) > 32:
                            del pool[key][max(pool[key])]
        del data
    groups = sorted(counts.keys() - excluded)
    multiplicity = Counter()
    for name in groups:
        multiplicity.update(counts[name])
    samples = []
    for name in groups:
        keys = [k for k in sorted(pool[name]) if multiplicity[k] == 1][:6]
        if len(keys) != 6:
            raise ValueError("incomplete sample")
        samples.append([pool[name][k] for k in keys])
    if not samples:
        raise ValueError("empty sample")
    return samples


def score(tokenizer, samples, offset):
    if len(samples) != 57 or offset not in (0, 3) or any(len(g) != 6 for g in samples):
        raise ValueError("incomplete study coverage")
    digest = hashlib.sha256()
    data = []
    index = 0
    for group in samples:
        pairs = []
        for text in group[offset:offset + 3]:
            enc = tokenizer.encode(text)
            labels = bytearray(len(text))
            for match in SPAN.finditer(text):
                a, b = match.span(1)
                labels[a:b] = b"\1" * (b - a)
            selected = [any(labels[a:b]) for a, b in enc.offsets]
            if not any(selected[1:]):
                raise ValueError("unscored observation")
            payload = json.dumps([index, enc.ids, selected], separators=(",", ":"))
            digest.update((payload + "\n").encode())
            pairs.extend(probabilities(enc.ids, selected))
            index += 1
        data.append([len(pairs), *[math.fsum(-math.log(p) for p in ps) / len(pairs)
                                   for ps in zip(*pairs, strict=True)]])
    if sum(entry[0] for entry in data) != {0: 4194, 3: 4080}[offset]:
        raise ValueError("unexpected number of scored choices")
    return dict(rows=index, sha256=digest.hexdigest(), columns=["tokens", "repeat", "frequency"],
                by_study=data)


def main():
    from tokenizers import Tokenizer

    raw = download(TOK, "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4")
    tokenizer = Tokenizer.from_str(raw.decode())
    tokenizer.enable_truncation(max_length=1024)
    groups = selection()
    print(json.dumps([score(tokenizer, groups, i) for i in [0, 3]], separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Never include a failed row or source URL in public logs.
        raise SystemExit("Public training split check stopped: " + type(error).__name__) from None
