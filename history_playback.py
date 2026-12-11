import json
import pickle

def play_sim(path="", filename="", topological=False, one_for_all=False, vision_radius=10, comm_or_topo=5, seed=0, k=0, save=False):

    with open("setup.json", 'r') as file:
        data = json.load(file)
        data["K"] = k
        data["seed"] = seed
        data["topological"] = ("1" if topological else "0")
        data["one_for_all"] = ("1" if one_for_all else "0")
        data["vision_radius"] = vision_radius
        data["comm_radius"] = comm_or_topo
        data["Topo_n"] = comm_or_topo
        
    with open("setup.json", 'w') as file:
        json.dump(data, file, indent=4)

    if not path:
        path = "simulations/" + "topo/" if topological else "metric/"

    if not filename:
        topo_name = "Set_topological=" + ("1" if topological else "0")
        print(topo_name)
        one_for_all_name = "_one_for_all=" + ("1" if one_for_all else "0")
        print(one_for_all_name)
        vision_radius_name = "_vision_radius=" + str(vision_radius)
        print(vision_radius_name)
        comm_name = ("_Topo_n=" if topological else "_comm_radius=") + str(comm_or_topo)
        print(comm_name)
        filename = topo_name + one_for_all_name + vision_radius_name + comm_name

    with open(path+filename + ".pkl", 'rb') as file:
        histories = pickle.load(file)[seed][k]
        if save:
            export_video(histories)
            from arena import export_video
        else:
            from arena import main as player
            player(histories, opts={"trails": False, "rings": False, "links": False, "theme": "classic", "hud": True})



# Plays back a video of an already computed run
# MUST HAVE THE DATA ALREADY COMPUTED
play_sim(
        path="",                # Allows for exact pathing (ex. "simulations/topo/")
        filename="",            # Allows for exact filenames (ex. "Set_topological=0_one_for_all=0_vision_radius=10_comm_radius=10")
        topological=1,          # Sets topological IF no filename given
        one_for_all=0,          # Sets one_for_all IF no filename given
        vision_radius=10,       # Sets vision_radius IF no filename given
        comm_or_topo=2,         # Sets comm_radius or Topo_n IF no filename given
        seed=3,                 # Sets the seed
        k=3,                    # Sets the information horizon
        save=False              # True will save a video, false will just open the player
    )