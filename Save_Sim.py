from scheduler import scheduler
from arena import main as player
import pickle



def save_sim(filename):
    print(filename + ".pkl")
    with open(filename + ".pkl", 'wb') as file:
        histories = scheduler((50, 50), ())
        pickle.dump(histories, file)


def play_sim(filename):
    with open(filename + ".pkl", 'rb') as file:
        histories = pickle.load(file)
        player(histories)



# save_sim("simulations/metric/test")
play_sim("simulations/metric/test")