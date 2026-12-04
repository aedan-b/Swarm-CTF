from scheduler import scheduler
from arena import main as player
import pickle
import json
import argparse
from pathlib import Path
parser = argparse.ArgumentParser()
parser.add_argument("--config", default="setup.json", help="Path to simulation configuration")
args = parser.parse_args()
config_path = Path(__file__).parent / args.config
with open(config_path, "r") as f:
    data = json.load(f)
filename = config_path.stem


topo = data["topological"]
save = False
play = True
def save_sim(filename):
    print(filename + ".pkl")
    with open(filename + ".pkl", 'wb') as file:
        histories = scheduler((50, 50), (), topo)
        pickle.dump(histories, file)

def play_sim(path, filename):
    filename = filename[6:]
    with open(path+filename + ".pkl", 'rb') as file:
        histories = pickle.load(file)
        player(histories)


#you can either run form command line
#python3 Save_Sim.py --config configs/setup_metric_Normal_k0s0.json
#or turn on RUNLOOP and save all sims
RUNLOOP = False
if RUNLOOP:
    for s in range(10):
        for comms in ["metric_", "topo_"]:
            for mode in ["OFA_", "Normal_"]:
                for k in range(5):
                    name = comms + mode + "k" + str(k) + "s" + str(s)
                    filename = "configs/setup_" + name + ".json"

                    with open(filename, "r", encoding="utf-8") as file:
                        data = json.load(file)
                    if data["topological"] == 0:
                        save_sim("simulations/metric/"+name)
                    else:
                        save_sim("simulations/topo/"+name)
else:
    if not topo:
        if save: save_sim("simulations/metric/"+filename)
        if play: play_sim("simulations/metric/",filename)
    else:
        if save: save_sim("simulations/topo/"+filename)
        if play: play_sim("simulations/topo/",filename)

