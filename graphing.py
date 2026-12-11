import pickle
import json
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from pathlib import Path
import numpy as np
import seaborn as sns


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


def graph(filename, graph_steps=False, graph_att_left=False, graph_win_rate=False, average=True):
    data = __transpose(grab_data(filename))
    test = np.array(data)

    succesful_K_values = []
    succesful_step_list = []
    succesful_attackers = []

    unsuccesful_K_values = []
    unsuccesful_step_list = []
    unsuccesful_attackers = []

    average_attackers = []

    all_K_values = [i for i in range(len(data))]
    average_steps = []
    win_rates = []


    baseline = [seed[1] == 0 for seed in test[0]]
    improved = []
    regressed = []
    unchanged = []

    for K, trials in enumerate(test):
        step_total = 0
        attacker_total = 0
        win_rate = 0

        improved_K = 0
        regressed_K = 0
        unchanged_K = 0

        for i, seed in enumerate(trials):
            steps = seed[0]
            attackers = seed[1]

            success = attackers == 0
            baseline_success = baseline[i]

            if attackers:
                unsuccesful_K_values.append(K)
                unsuccesful_step_list.append(steps)
                unsuccesful_attackers.append(attackers)
            else:
                succesful_K_values.append(K)
                succesful_step_list.append(steps)
                succesful_attackers.append(attackers)
                win_rate += 1

            # Pairwise comparison against K=0
            if not baseline_success and success:
                improved_K += 1
            elif baseline_success and not success:
                regressed_K += 1
            else:
                unchanged_K += 1

            step_total += steps
            attacker_total += attackers

        n = len(trials)

        win_rates.append(100 * win_rate / n)
        average_steps.append(step_total / n)
        average_attackers.append(attacker_total / n)

        improved.append(improved_K)
        regressed.append(regressed_K)
        unchanged.append(unchanged_K)

    # for K, trials in enumerate(data):
    #     step_total = 0
    #     attacker_total = 0
    #     win_rate = 0
    #     for seed in trials:
    #         steps = seed[0] # type: ignore
    #         attackers = seed[1] # type: ignore
    #         if attackers:
    #             unsuccesful_K_values.append(K)
    #             unsuccesful_step_list.append(steps)
    #             unsuccesful_attackers.append(attackers)
    #         else:
    #             succesful_K_values.append(K)
    #             succesful_step_list.append(steps)
    #             succesful_attackers.append(attackers)
    #             win_rate += 1

    #         step_total+=steps
    #         attacker_total += attackers

    #     win_rate = 100*win_rate/len(trials)
    #     win_rates.append(win_rate)

    #     average_steps.append(step_total/len(trials))
    #     average_attackers.append(attacker_total/len(trials))

    fig, ax1 = plt.subplots()

    if graph_steps:
        print("what")
        ax1.plot(succesful_K_values, succesful_step_list, 'bo', label="Flag Defended")
        ax1.plot(unsuccesful_K_values, unsuccesful_step_list, 'ro', label="Flag Captured")
        ax1.axis((-0.25, 4.25, 100, 250))

        if average: ax1.plot(all_K_values, average_steps, 'b', label="Average")
        ax1.set_ylabel('Number of Simulated Steps')


    if graph_att_left:
        ax1.plot(succesful_K_values, succesful_attackers, 'bo', label="Flag Defended")
        ax1.plot(unsuccesful_K_values, unsuccesful_attackers, 'ro', label="Flag Captured")
        ax1.axis((-0.25, 4.25, -1, 20))
    
        if average: ax1.plot(all_K_values, average_attackers, 'r', label="Average")
        ax1.set_ylabel('Number of Surviving Attackers')

    if graph_win_rate:
        ax2 = ax1.twinx()
        ax2.set_ylabel('Win Rate')
        ax2.plot(all_K_values, win_rates, 'g', label="Win-Rate")
        ax2.axis((-0.25, 4.25, -5, 105))
        ax2.legend(loc= "upper right")
        

    file = filename[filename.find('/')+1:]
    file = file[file.find('/')+1:]
    topo = int(file[file.find('Set_Topological=')+len('Set_Topological=')+1])
    file = filename[filename.find('/')+1:]
    file = file[file.find('/')+1:]
    topo = int(file[file.find('Set_Topological=')+len('Set_Topological=')+1])
    one_for_all = int(file[file.find('one_for_all=')+len('one_for_all=')])
    vision_radius = file[file.find('vision_radius=')+len('vision_radius='):file.find('vision_radius=')+len('vision_radius=')+2]
    comm_var = file[file.rfind('=')+1:]

    graph_title = "25 Defenders Against 50 Attackers"
    vision_title = " with Vision Radius of " + vision_radius
    topo_title = " with Topological Communication"
    topo_n_title = " to " + comm_var + " neighbors"
    metric_title = " with Metric Communication"
    comm_radius_title = " with range of " + comm_var
    one_for_all_title = " Against a 'One for All' Strategy"
    all_for_one_title = " Against a 'Bum-Rush' Strategy"

    total_title = (
            graph_title + 
            vision_title + 
            (topo_title + topo_n_title)*((topo)) + 
            (metric_title + comm_radius_title)*(not (topo)) + 
            one_for_all_title*(one_for_all) + 
            all_for_one_title*(not one_for_all)
        )

    ax1.set_title(total_title, wrap=True)
    plt.xticks([0,1,2,3,4])
    plt.xlabel('K value')
    ax1.legend(loc= "upper left")
    # ax2.legend()

    # plt.savefig("simulations/topo" + str(file) + "png", dpi = 300)
    plt.savefig("simulations/metric_graphs/" + str(file) + "png", dpi = 300)
    plt.close()
    # plt.show()

    K_values = np.arange(1,len(improved))
    width = 0.35

    plt.figure(figsize=(9, 5))

    plt.bar(K_values - width/2, improved[1:], width, label="Improved")
    plt.bar(K_values + width/2, regressed[1:], width, label="Regressed")

    plt.xlabel("Information Horizon (K)")
    plt.ylabel("Number of Seeds (out of 100)")
    plt.title("Paired Outcomes Relative to K=0")

    plt.xticks(K_values)
    plt.legend()
    plt.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    # plt.show()
    plt.close()
    return improved, regressed


def __transpose(data):
    data_T = [[0 for i in range(len(data))] for j in range(len(data[0]))]

    for i in range(len(data)):
        for j in range(len(data[0])):
            data_T[j][i] = data[i][j]

    return data_T

def plot_comparison(results, topo, K, one_for_all):

    visions = sorted(set(key[2] for key in results))
    neighbors = sorted(set(key[3] for key in results))

    matrix = np.full((len(neighbors), len(visions)), np.nan)

    for i, n in enumerate(neighbors):
        for j, vision in enumerate(visions):

            key = (topo, one_for_all, vision, n, K)

            if key in results:
                values = results[key]
                matrix[i, j] = (
                    values["improved"] - values["regressed"]
                )

    plt.figure(figsize=(8, 5))

    sns.heatmap(
        matrix,
        annot=True,
        fmt=".0f",
        cmap="RdYlGn",
        center=0,
        xticklabels=visions,
        yticklabels=neighbors
    )

    plt.title(f"Metric Communication: K={K}, Attacker Strategy={one_for_all}")
    plt.xlabel("Vision Radius")
    plt.ylabel("Number of Neighbors (Topo_n)")

    plt.tight_layout()
    plt.show()


# print(__transpose(fake_save_data()))

folder = Path("simulations")
results = {}

for file_path in folder.glob("*.pkl"):

    filename = file_path.name

    file = filename

    print(file)

    topo = int(file[file.find('Set_Topological=')+len('Set_Topological=')+1])
    one_for_all = int(file[file.find('one_for_all=')+len('one_for_all=')])
    vision = file[file.find('vision_radius=')+len('vision_radius='):file.find('vision_radius=')+len('vision_radius=')+2]
    comm = file[file.rfind('=')+1]

    # print([topo, one_for_all, vision, comm])

    improved, regressed = graph("simulations/" + file_path.name[:-4],
                        graph_steps=False, 
                        graph_att_left=True, 
                        graph_win_rate=True,
                        average=True
                    )

    for K in range(1, len(improved)):

        key = (topo, one_for_all, vision, comm, K)

        results[key] = {
            "improved": improved[K],
            "regressed": regressed[K]
        }

plot_comparison(results, 0, 1, 0)
plot_comparison(results, 0, 2, 0)
plot_comparison(results, 0, 3, 0)
plot_comparison(results, 0, 4, 0)

plot_comparison(results, 0, 1, 1)
plot_comparison(results, 0, 2, 1)
plot_comparison(results, 0, 3, 1)
plot_comparison(results, 0, 4, 1)
folder = Path("simulations/metric")

# Loop through all .txt files in the folder
# for file_path in folder.glob("*.pkl"):
    
#     improved, regressed = graph(
#             "simulations/" + file_path.name[:-4], 
#             graph_steps=False, 
#             graph_att_left=True, 
#             graph_win_rate=True,
#             average=True
#         )
    # graph(
    #         "simulations/metric/" + file_path.name[:-4], 
    #         graph_steps=False, 
    #         graph_att_left=True, 
    #         graph_win_rate=True,
    #         average=True
    #     )
# graph(
#         "simulations/Set_topological=1_one_for_all=0_vision_radius=20_Topo_n=2", 
#         graph_steps=False, 
#         graph_att_left=True, 
#         graph_win_rate=True,
#         average=True
#     )