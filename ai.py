import json, os

AI_MEMORY_FILE = "ai_memory.json"

DEFAULT_AI_MEMORY = {
    "aggression": 1.0,
    "terrain_bias": 1.0,
    "range_bias": 1.0
}

def load_ai_memory():
    if os.path.exists(AI_MEMORY_FILE):
        with open(AI_MEMORY_FILE,"r") as f:
            return json.load(f)
    return DEFAULT_AI_MEMORY.copy()

def save_ai_memory(mem):
    with open(AI_MEMORY_FILE,"w") as f:
        json.dump(mem,f,indent=2)

def ai_learn(mem, success):
    delta = 0.05
    if success:
        mem["aggression"] += delta
        mem["range_bias"] += delta
    else:
        mem["aggression"] -= delta
        mem["terrain_bias"] += delta

    for k in mem:
        mem[k] = max(0.3, min(3.0, mem[k]))
