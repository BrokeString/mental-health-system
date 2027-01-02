"""Windows launcher. Python 3.11 + Node 22/24. Only downloads missing dependencies."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
import zipfile

ROOT = Path(__file__).resolve().parent
RUN = ROOT / "runtime"
PY = ROOT / ".venv/Scripts/python.exe"
MODEL = RUN / "model.gguf"
URL = "http://127.0.0.1:8765"
HASH = "bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517"
WEIGHTS = ["https://modelscope.cn/models/unsloth/Qwen3.5-0.8B-GGUF/resolve/master/",
           "https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/resolve/main/"]


def valid(path):
    if not path.is_file():
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()==HASH


def setup(model=True):
    os.chdir(ROOT)
    RUN.mkdir(exist_ok=True)
    if not PY.exists():
        subprocess.run([sys.executable,"-m","venv",".venv"],check=True)
    marker = ROOT / ".venv/ready"
    spec = (ROOT / "requirements.txt").read_text(encoding="utf8")
    if not marker.exists() or marker.read_text(encoding="utf8")!=spec:
        cmd = [str(PY),"-m","pip","install","--disable-pip-version-check","-r","requirements.txt"]
        if (RUN/"wheels").is_dir():
            cmd += ["--no-index","--find-links",str(RUN/"wheels")]
        subprocess.run(cmd,check=True)
        marker.write_text(spec,encoding="utf8")
    try:
        subprocess.run([str(PY), "-X", "utf8", "semantic.py"], check=True)
    except subprocess.CalledProcessError:
        print("语义索引准备失败，使用字符检索。", flush=True)
    if not model:
        return
    if not shutil.which("node"):
        raise RuntimeError("请安装 Node.js 22 或 24，或执行 start.cmd --extract。")
    if not (ROOT/"llm/node_modules/node-llama-cpp/dist/index.js").exists():
        if (RUN/"node-win64.zip").exists():
            with zipfile.ZipFile(RUN/"node-win64.zip") as z:
                z.extractall(ROOT/"llm")
        else:
            subprocess.run([shutil.which("npm.cmd") or "npm.cmd","ci","--ignore-scripts","--omit=optional",
                            "--no-audit","--no-fund"],cwd=ROOT/"llm",check=True)
    if not valid(MODEL):
        tmp = RUN/"model.part"
        for url in WEIGHTS:
            print("正在下载并校验 Qwen3.5-0.8B（约 533 MB）…",flush=True)
            try:
                with urllib.request.urlopen(url+"Qwen3.5-0.8B-Q4_K_M.gguf", timeout=120) as f, tmp.open("wb") as out:
                    shutil.copyfileobj(f,out)
                if valid(tmp):
                    tmp.replace(MODEL)
                    break
            except OSError as error:
                print(error)
        else:
            raise RuntimeError("模型下载或校验失败，请按 README 手动放置模型，或执行 start.cmd --extract。")


def health(url):
    try:
        with urllib.request.urlopen(url,timeout=2) as r:
            return json.load(r)
    except (OSError,ValueError):
        return {}


def ensure(url, key, cmd, children):
    if health(url).get(key):
        return
    proc = subprocess.Popen(cmd,cwd=ROOT)
    children.append(proc)
    for _ in range(180):
        if health(url).get(key):
            return
        if proc.poll() is not None:
            raise RuntimeError("服务启动失败，请检查端口和依赖。")
        time.sleep(.5)
    raise RuntimeError("启动超时，请检查控制台信息。")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--extract",action="store_true")
    parser.add_argument("--setup-only",action="store_true")
    parser.add_argument("--no-browser",action="store_true")
    args = parser.parse_args()
    setup(not args.extract)
    if args.setup_only:
        return
    children=[]
    try:
        if not args.extract:
            ensure("http://127.0.0.1:8766/health","capacity",["node","llm/server.mjs"],children)
        ensure(URL+"/api/health","stats",[str(PY),"-X","utf8","app.py"],children)
        print("访问", URL, "，按 Ctrl+C 关闭本窗口启动的服务。",flush=True)
        if not args.no_browser:
            webbrowser.open(URL)
        while children and all(p.poll() is None for p in children):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in children:
            if p.poll() is None:
                p.terminate()


if __name__=="__main__":
    main()
