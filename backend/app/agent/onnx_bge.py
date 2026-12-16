"""Memory-constrained Render profile of BGE small English v1.5."""

from functools import lru_cache

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


@lru_cache(maxsize=1)
def load():
    tokenizer = Tokenizer.from_file("/opt/onnx/tokenizer.json")
    tokenizer.enable_truncation(max_length=512)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(
        "/opt/onnx/model_quantized.onnx",
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )
    return tokenizer, session


def encode(text):
    tokenizer, session = load()
    encoded = tokenizer.encode(text)
    inputs = {
        "input_ids": [encoded.ids],
        "attention_mask": [encoded.attention_mask],
        "token_type_ids": [encoded.type_ids],
    }
    arrays = {
        item.name: np.array(inputs[item.name], dtype=np.int64)
        for item in session.get_inputs()
    }
    vector = session.run(None, arrays)[0][0, 0]
    return (vector / np.linalg.norm(vector)).tolist()
