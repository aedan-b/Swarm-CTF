from scheduler import scheduler
from arena import main as player
import pickle
import json
from loader import data, config_path
filename = config_path.stem


# topo = data["topological"]
# save = False
# play = True
# def save_sim(filename):
#     print(filename + ".pkl")
#     with open(filename + ".pkl", 'wb') as file:
#         histories = scheduler((50, 50), (), topo)
#         pickle.dump(histories, file)

# def play_sim(path, filename):
#     filename = filename[6:]
#     with open(path+filename + ".pkl", 'rb') as file:
#         histories = pickle.load(file)
#         player(histories)


def run_set(map):
    set = []
    filename = "Set"
    with open("configs/setup_default.json","r") as f: data = json.load(f)
    for key in map.keys():
        filename = filename + "_"+key+"="+str(map[key])
        data[key] = map[key]
    for seed in range(1,11):
        data["seed"] = seed
        block = []
        for k in range(5):
            data["K"] = k
            with open("setup.json", "w", encoding="utf-8") as file: json.dump(data, file, indent=4)
            histories = scheduler(data, (50, 50), (), data["topological"])
            block.append(histories)
        set.append(block)
    print(filename)
    with open("simulations/"+filename + ".pkl", 'wb') as file:
        #history == set[seed][k]
        pickle.dump(set, file)

#-----------------------------------

one_for_all = [0,1]
comms_radius = [15,25,35,45]
vison_radius = [10,15,20,25]
topo_n = [2,3,4]
#topological
map={}
map["topological"] = 1
for mode in one_for_all:
    map["one_for_all"] = mode
    for radius in vison_radius:
        map["vision_radius"] = radius
        for n in topo_n:
            map["Topo_n"] = n
            run_set(map)

#metric
# map={}
# map["topological"] = 0
# for mode in one_for_all:
#     map["one_for_all"] = mode
#     for radius in vison_radius:
#         map["vision_radius"] = radius
#         for c_radius in comms_radius:
#             map["comms_radius"] = c_radius
#             run_set(map)
#         map.pop("comms_radius",None)


#------------------------------
    
#you can either run form command line
#python3 Save_Sim.py --config configs/setup_metric_Normal_k0s0.json
#or turn on RUNLOOP and save all sims
# RUNLOOP = False
# if RUNLOOP:
#     for s in range(10):
#         for comms in ["metric_", "topo_"]:
#             for mode in ["OFA_", "Normal_"]:
#                 for k in range(5):
#                     name = comms + mode + "k" + str(k) + "s" + str(s)
#                     filename = "configs/setup_" + name + ".json"

#                     with open(filename, "r", encoding="utf-8") as file:
#                         data = json.load(file)
#                     if data["topological"] == 0:
#                         save_sim("simulations/metric/"+name)
#                     else:
#                         save_sim("simulations/topo/"+name)

# else:
#     if not topo:
#         if save: save_sim("simulations/metric/"+filename)
#         if play: play_sim("simulations/metric/",filename)
#     else:
#         if save: save_sim("simulations/topo/"+filename)
#         if play: play_sim("simulations/topo/",filename)

