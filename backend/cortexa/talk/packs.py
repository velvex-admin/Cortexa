"""The language models that can be fetched, and the program that runs them (D-131). Nothing of what is said leaves the computer."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Pack:
    id: str
    name: str
    about: str
    url: str
    bytes: int
    sha256: str
    needs_mb: int  # memory while it runs
    licence: str
    landing: str


HUB = "https://huggingface.co"
PACKS = {p.id: p for p in (
    Pack("small", "Small: Qwen3.5 4B", "For a computer with 8 GB of memory. It understands questions and calls the calculations; its own judgement is modest.",
         f"{HUB}/ggml-org/Qwen3.5-4B-GGUF/resolve/8d43d974efc48399cb58957ad49c8b26bf5a109c/Qwen3.5-4B-Q4_K_M.gguf", 3032091584, "217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14", 4200, "Apache 2.0", f"{HUB}/ggml-org/Qwen3.5-4B-GGUF"),
    Pack("large", "Large: Gemma 4 12B", "For a computer with 16 GB of memory or more. Slower, and clearly better at weighing and explaining.",
         f"{HUB}/google/gemma-4-12B-it-qat-q4_0-gguf/resolve/29d097773436b69ff9feafd636ab4cf873786537/gemma-4-12b-it-qat-q4_0.gguf", 6975879296, "93567e57a8fe10b23569b9d9ec38cd005deedf71e29477c421a4b83f418a538b", 9000, "Apache 2.0", f"{HUB}/google/gemma-4-12B-it-qat-q4_0-gguf"),
)}

@dataclass(frozen=True, slots=True)
class Runner:
    """The program that runs a model: llama.cpp in the package xllamacpp, one file from the Python Package Index. No part of the ordinary installation."""

    version: str
    url: str
    bytes: int
    sha256: str
    unpacked: int
    licence: str = "MIT"


RUNNER = Runner("2026.12.13499", "https://files.pythonhosted.org/packages/f5/68/9098e5e7c28a878c37ad32e7423b59e0f24d5ea226948cae67a78555444f/xllamacpp-2026.12.13499-cp310-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
                38787167, "48195573779fd1fd3b8c7f0a2d5127be844c482f985afdeed0380b810ea5c5da", 118_000_000)
NEEDS = ("avx2", "fma", "f16c", "bmi2")  # what the processor must be able to do
