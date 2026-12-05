import pickle
import json


def grab_data(filename):
    with open(filename, 'rb') as file:
        KbyS = pickle.load(file)

    with open("configs/setup_default.json", 'r') as file:
        default_data = json.load(file)

    save_data = []
    # save_data will be a 2D graph of K by Seed with a tuple in each slot that saves the run length and how many attackers survived
    #   [
    #       [(len, num_att), (), (), (), ()...],
    #       [(), (), ...]
    #       ...
    #   ]
    # See also, fake_save_data() for a dummy set of data
    

    for K in KbyS:
        K_data = []

        for S in K:
            attackers_alive = 0
            defender_history = S[0]
            attacker_history = S[1]

            if len(defender_history) == default_data["max_frames"]:
                print("\033[41mHow the hell did you do this\033[00m")
                continue

            for attacker in attacker_history[-1]:
                if not attacker.x == 9999:
                    attackers_alive += 1
                    

            K_data.append((len(defender_history), attackers_alive))

        save_data.append(K_data)


def fake_save_data():
    return [
        [(200, 0), (204, 0), (341, 0), (196, 0), (176, 1), (267, 0), (245, 2), (143, 4), (213, 0), (234, 0)],
        [(321, 0), (346, 6), (357, 10), (298, 0), (297, 1), (289, 0), (276, 0), (201, 7), (314, 0), (246, 0)],
        [(357, 0), (348, 0), (356, 0), (329, 0), (402, 0), (325, 0), (296, 0), (213, 0), (213, 0), (234, 0)],
        [(357, 0), (348, 0), (356, 0), (329, 0), (402, 0), (325, 0), (296, 0), (213, 0), (213, 0), (234, 0)],
        [(357, 0), (348, 0), (356, 0), (329, 0), (402, 0), (325, 0), (296, 0), (213, 0), (213, 0), (234, 0)]
    ]


def graph_steps(filename):
    data = grab_data(filename)
    