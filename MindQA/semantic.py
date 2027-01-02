"""Local Chinese sentence embeddings. Model files and generated vectors stay local."""
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import requests

from prepare import ROOT, CACHE, fingerprint


BASE = "https://modelscope.cn/models/Xenova/bge-small-zh-v1.5/resolve/master/"
FILES = {
    "bge.onnx": ("onnx/model_quantized.onnx", "15b717c382bcb518ba457b93ea6850ede7f4f1cd8937454aa06972366cd19bcc"),
    "bge.json": ("tokenizer.json", "48cea5d44424912a6fd1ea647bf4fe50b55ab8b1e5879c3275f80e339e8fae26"),
}
RUNTIME = ROOT / "runtime"


def verified(path, expected):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected


def install():
    RUNTIME.mkdir(exist_ok=True)
    for name, (remote, digest) in FILES.items():
        target = RUNTIME / name
        if verified(target, digest):
            continue
        print("下载中文检索模型文件", name, flush=True)
        with requests.get(BASE + remote, timeout=90) as response:
            response.raise_for_status()
            if hashlib.sha256(response.content).hexdigest() != digest:
                raise ValueError("模型文件校验失败 " + name)
            target.write_bytes(response.content)


class SemanticIndex:
    def __init__(self, docs):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        if not all(verified(RUNTIME / n, v[1]) for n, v in FILES.items()):
            raise FileNotFoundError("请运行 python semantic.py 安装并校验语义模型")
        self.tokenizer = Tokenizer.from_file(str(RUNTIME / "bge.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        self.session = ort.InferenceSession(str(RUNTIME / "bge.onnx"), opts, providers=["CPUExecutionProvider"])
        CACHE.mkdir(exist_ok=True)
        key = hashlib.sha256((fingerprint() + str(FILES) + Path(__file__).read_text(encoding="utf8")).encode()).hexdigest()
        path = CACHE / ("bge-" + key + ".npy")
        if path.exists():
            self.matrix = np.load(path, allow_pickle=False)
        else:
            passages = [" ".join([d["title"], *d["queries"], d["body"]]) for d in docs.values()]
            self.matrix = np.vstack([self.encode(passages[i:i+16]) for i in range(0, len(passages), 16)])
            with NamedTemporaryFile(dir=CACHE, delete=False) as tmp:
                np.save(tmp, self.matrix)
            os.replace(tmp.name, path)

    def encode(self, texts):
        batch = self.tokenizer.encode_batch(texts)
        inputs = {name: np.array([getattr(item, attr) for item in batch], dtype=np.int64)
                  for name, attr in (("input_ids", "ids"), ("attention_mask", "attention_mask"),
                                     ("token_type_ids", "type_ids"))}
        vectors = self.session.run(None, inputs)[0][:, 0, :]
        return vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-8)

    def scores(self, question):
        query = self.encode(["为这个句子生成表示以用于检索相关文章：" + question])[0]
        return self.matrix @ query


if __name__ == "__main__":
    from prepare import cards
    install()
    print("语义索引", SemanticIndex(cards()).matrix.shape)
