import json
import os
import hashlib

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache")

def _cache_path(stage: str, key: str) -> str:
    safe_key = hashlib.md5(key.encode()).hexdigest()
    stage_dir = os.path.join(CACHE_DIR, stage)
    os.makedirs(stage_dir, exist_ok=True)
    return os.path.join(stage_dir, f"{safe_key}.json")

def cache_get(stage: str, key: str):
    path = _cache_path(stage, key)
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return None

def cache_set(stage: str, key: str, data):
    path = _cache_path(stage, key)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

def cache_exists(stage: str, key: str) -> bool:
    return os.path.exists(_cache_path(stage, key))
