from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

revision = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
files = [
    "config.json",
    "config_sentence_transformers.json",
    "1_Pooling/config.json",
    "modules.json",
    "sentence_bert_config.json",
    "special_tokens_map.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "vocab.txt",
    "model.safetensors",
]
target = Path("/opt/bge")
(target / "1_Pooling").mkdir(parents=True, exist_ok=True)
for file in files:
    with urlopen(
        f"https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/{revision}/{file}",
        timeout=180,
    ) as response:
        data = response.read()
    if (
        file == "model.safetensors"
        and sha256(data).hexdigest()
        != "3c9f31665447c8911517620762200d2245a2518d6e7208acc78cd9db317e21ad"
    ):
        raise ValueError("Unexpected weights checksum")
    (target / file).write_bytes(data)
