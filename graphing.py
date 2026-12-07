import pickle
import json
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


def grab_data(filename):
    with open(filename + '.pkl', 'rb') as file:
        SbyK = pickle.load(file)

    with open("configs/setup_default.json", 'r') as file:
        default_data = json.load(file)

    save_data = []
    # save_data will be a 2D graph of Seed by K with a tuple in each slot that saves the run length and how many attackers survived
    #   [
    #       [(len, num_att), (), (), (), ()...],
    #       [(), (), ...]
    #       ...
    #   ]
    # See also, fake_save_data() for a dummy set of data
    

    for S in SbyK:
        S_data = []

        for K in S:
            attackers_alive = 0
            defender_history = K[0]
            attacker_history = K[1]

            if len(defender_history) == default_data["max_frames"]:
                print("\033[41mHow the hell did you do this\033[00m")
                continue

            for attacker in attacker_history[-1]:
                if not attacker.x == -9999:
                    attackers_alive += 1
                    

            S_data.append((len(defender_history), attackers_alive))

        save_data.append(S_data)

    return save_data


def fake_save_data():
    return [
        [(200, 0), (204, 0), (341, 0), (196, 0), (176, 1)],
        [(267, 0), (245, 2), (143, 4), (213, 0), (234, 0)],
        [(321, 0), (346, 6), (357, 9), (298, 0), (297, 1)],
        [(289, 0), (276, 0), (201, 7), (314, 0), (246, 0)],
        [(357, 0), (348, 0), (356, 0), (329, 0), (402, 0)],
        [(325, 0), (296, 0), (213, 0), (213, 0), (234, 0)],
        [(357, 0), (348, 0), (356, 0), (329, 0), (402, 0)],
        [(325, 0), (296, 0), (213, 0), (213, 0), (234, 0)],
        [(357, 0), (348, 0), (356, 0), (329, 0), (402, 0)],
        [(325, 0), (296, 0), (213, 0), (213, 0), (234, 0)]
    ]


def graph(filename, att_left=False, s_average=False, u_average=False):
    data = __transpose(grab_data(filename))

    succesful_K_values = []
    succesful_step_list = []
    unsuccesful_K_values = []
    unsuccesful_step_list = []

    all_K_values = [i for i in range(len(data))]
    succesful_average = []
    unsuccesful_average = []

    for K, trials in enumerate(data):
        s_step_total = 0
        s_count = 0
        u_step_total = 0
        u_count = 0
        for seed in trials:
            steps = seed[att_left] # type: ignore
            attackers = seed[1] # type: ignore
            if attackers:
                unsuccesful_K_values.append(K)
                unsuccesful_step_list.append(steps)
                u_step_total += steps
                u_count += 1
            else:
                succesful_K_values.append(K)
                succesful_step_list.append(steps)
                s_step_total += steps
                s_count += 1

        if u_count == 0: u_count = 1
        if s_count == 0: s_count = 1
        succesful_average.append(s_step_total/s_count)
        unsuccesful_average.append(u_step_total/u_count)

    plt.plot(succesful_K_values, succesful_step_list, 'bo', label="Flag Defended")
    plt.plot(unsuccesful_K_values, unsuccesful_step_list, 'ro', label="Flag Captured")
    if s_average: plt.plot(all_K_values, succesful_average, 'b', label="Defended Average")
    if u_average: plt.plot(all_K_values, unsuccesful_average, 'r', label="Captured Average")
    plt.axis((-0.25, 4.25, 100, 250))
    plt.xticks([0,1,2,3,4])
    plt.xlabel('K value')
    plt.ylabel('Number of Simulated Steps' if not att_left else 'Number of Surviving Attackers')
    plt.legend()
    plt.show()



def __transpose(data):
    data_T = [[0 for i in range(len(data))] for j in range(len(data[0]))]

    for i in range(len(data)):
        for j in range(len(data[0])):
            data_T[j][i] = data[i][j]

    return data_T


# print(__transpose(fake_save_data()))
graph("simulations/Set_topological=1_one_for_all=0_vision_radius=10_Topo_n=2", s_average=True, u_average=False)
    