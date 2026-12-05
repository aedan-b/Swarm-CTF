import json
import argparse
from pathlib import Path
parser = argparse.ArgumentParser()
parser.add_argument("--config", default="setup.json", help="Path to simulation configuration")
args = parser.parse_args()
config_path = Path(__file__).parent / args.config
with open(config_path, "r") as f:
    data = json.load(f)

for s in range(10):
    data["seed"] = s+1
    for comms in ["metric_", "topo_"]:
        if comms == "metric_": data["topological"] = 0
        else: data["topological"] = 1
        for mode in ["OFA_", "Normal_"]:
            if mode == "OFA_": data["one_for_all"][0] = 1
            else: data["one_for_all"] = 0
            for k in range(5):
                data["K"] = k
                name = comms + mode + "k" + str(k) + "s" + str(s)
                data["experiment"] = name
                filename = "configs/setup_" + name + ".json"
                with open(filename, "w", encoding="utf-8") as file:
                    json.dump(data, file, indent=4)