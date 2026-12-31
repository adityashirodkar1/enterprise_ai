"""Run bundled model weights using the separate, CUDA-enabled Python environment."""

import gc
import json
import sys

import torch
from transformers import AutoConfig, AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = (torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16) if device == "cuda" else torch.float32
    model = tokenizer = loaded = None

    for line in sys.stdin:
        try:
            request = json.loads(line)
            path = request["path"]
            if loaded != path:
                model = tokenizer = loaded = None
                gc.collect()
                if device == "cuda":
                    torch.cuda.empty_cache()
                config = AutoConfig.from_pretrained(path, local_files_only=True)
                model_class = AutoModelForImageTextToText if config.model_type == "gemma4" else AutoModelForCausalLM
                tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
                model = model_class.from_pretrained(path, dtype=dtype, local_files_only=True).eval().to(device)
                loaded = path

            messages = [
                {"role": "system", "content": request["system"]},
                {"role": "user", "content": request["user"]},
            ]
            prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            inputs = tokenizer(prompt, add_special_tokens=False, return_tensors="pt").to(device)
            with torch.inference_mode():
                output = model.generate(**inputs, do_sample=False, max_new_tokens=request["max_tokens"])
            text = tokenizer.decode(output[0, inputs.input_ids.shape[1]:], skip_special_tokens=True)
            result = {"text": text}
            del inputs, output
        except Exception as exc:
            result = {"error": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
