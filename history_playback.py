from scheduler import scheduler
from loader import data
import pickle
from arena import main as player

topo = data["topological"]
save = False
play = True
def save_sim(filename):
    print(filename + ".pkl")
    with open(filename + ".pkl", 'wb') as file:
        histories = scheduler((50, 50), (), topo)
        pickle.dump(histories, file)

def play_sim(path, filename, seed=0, k=0):
    # filename = filename[6:]
    with open(path+filename + ".pkl", 'rb') as file:
        histories = pickle.load(file)[seed][k]
        player(histories)


play_sim(
        path="simulations/",
        filename="Set_topological=1_one_for_all=0_vision_radius=10_Topo_n=2", 
        seed=3, 
        k=2
    )