import math
import random
import time
import json

from Agents.defender_metric import Defender_Metric
from Agents.attacker import Attacker
from Types.message_grid import MessageGrid
from Types.message import Message
from Types.position import Position

with open("setup.json", "r") as f:
    data = json.load(f)

def test_broadcast_display():
    # Expected output:
    # A visual message grid with a diagonal line of different colored circles.
    message_grid = MessageGrid()
    for i in range(data["num_defenders"]):
        pos = Position(i*10, i*10)
        defender = Defender_Metric(data, i, pos)
        defender.known_threats.append(Message(0, [], Position(0,0), 0))
        defender.broadcast_messages(message_grid)

    print(message_grid)


def test_single_broadcast(sender_position, receiver_position):

    message_grid = MessageGrid()
    sender = Defender_Metric(data, 0, sender_position)
    receiver = Defender_Metric(data, 1, receiver_position)

    should_receive = math.sqrt((sender_position.x-receiver_position.x)**2+(sender_position.y-receiver_position.y)**2) <= data["comm_radius"]

    sender.known_threats.append(Message(0, [], Position(0,2), 0))
    sender.broadcast_messages(message_grid)
    receiver.read_messages(message_grid)

    passed = (len(receiver.messages) == 1*should_receive)
    
    print(message_grid)
    print("\033[0;0;41m" + "\033[0;0;42m"*passed + f"{sender_position}, {receiver_position} Test " + "Passed"*passed + "Failed"*(not passed) + "\033[00m")


def test_circle_broadcast(radius):
    for i in range(8):
        angle = math.pi/4*i
        x = radius*math.cos(angle)
        y = radius*math.sin(angle)

        test_single_broadcast(sender_position=Position(50,50), receiver_position=Position(50+x, 50+y))


def thorough_test_broadcast():
    for i in range(3):
        stage_names = ["half comm_radius", "at comm_radius", "just outside comm_radius"]
        stage_radii = [data["comm_radius"]/2, data["comm_radius"], data["comm_radius"]+0.01]
        print("\n" + stage_names[i])
        test_circle_broadcast(stage_radii[i])

def test_multi_broadcast():
    sender_1_position = Position(40, 50)
    receiver_position = Position(50, 50)
    sender_2_position = Position(60, 50)

    message_grid = MessageGrid()
    sender_1 = Defender(0, sender_1_position)
    sender_2 = Defender(2, sender_2_position)
    receiver = Defender(1, receiver_position)

    should_receive_1 = math.sqrt((sender_1_position.x-receiver_position.x)**2+(sender_1_position.y-receiver_position.y)**2) <= data["comm_radius"]
    should_receive_2 = math.sqrt((sender_2_position.x-receiver_position.x)**2+(sender_2_position.y-receiver_position.y)**2) <= data["comm_radius"]

    sender_1.enemy_positions.append(Position(0,2))
    sender_2.enemy_positions.append(Position(0,0))
    sender_1.broadcast_messages(message_grid)
    sender_2.broadcast_messages(message_grid)
    receiver.read_messages(message_grid)

    passed = (len(receiver.messages) == 1*should_receive_1 + 1*should_receive_2)    

    print("\033[0;0;41m" + "\033[0;0;42m"*passed + f"{sender_1_position}, {sender_2_position}, {receiver_position} Test " + "Passed"*passed + "Failed"*(not passed) + "\033[00m")


def num_defenders_random_test(seed):
    # WARNING: COMPUTATIONALLY INTENSIVE
    # USES COMBINATORIAL MATH TO CHECK ANSWER
    message_grid = MessageGrid()
    random.seed(seed)
    defenders = []
    for i in range(data["num_defenders"]):
        pos = Position(random.randrange(0, data["size"]*100)/100, random.randrange(0, data["size"]*100)/100)
        defender = Defender_Metric(data, i, pos)
        defenders.append(defender)
        defender.known_threats.append(Message(0, [], Position(0,0), 0))
        defender.broadcast_messages(message_grid)


    for defender in defenders:
        # Brute force check how many messages should have been received
        expected_message_count = 1
        for defender_2 in defenders:
            if defender == defender_2:
                continue
            
            received = (math.sqrt((defender.pos.x-defender_2.pos.x)**2+(defender.pos.y-defender_2.pos.y)**2) <= data["comm_radius"])
            expected_message_count += 1*received

        # actual message count
        defender.read_messages(message_grid)
        actual_message_count = len(defender.messages)
        
        if not (expected_message_count == actual_message_count):
            print(message_grid)
            color = 41 + defender.id%7
            print(f"Failed on \033[{color}mdefender {defender.id}\033[00m")
            print(f"expected {expected_message_count} messages, received {actual_message_count}")
            return

    print(message_grid)
    print("\033[42mFull field test success\033[00m")


def multi_step_line_test(steps):
    message_grid = MessageGrid()
    steps-=1

    defenders = []
    for i in range(steps):
        defenders.append(Defender(i, Position(i*data["comm_radius"], 0)))

    defenders[0].enemy_positions.append(Position(0, 0))

    for i in range(steps):
        for defender in defenders:
            defender.broadcast_messages(message_grid)
            defender.read_messages(message_grid)
        defenders[0].enemy_positions = []
        message_grid.clear()

    a = bool(defenders[-1].messages)
    b = data["K"]<=steps

    # print(f"a: {a}, b: {b}")

    passed = (a and b) or (not a and not b)
    color = 41+passed
    print(f"\033[{color}mLine test " + "passed"*passed + "failed"*(not passed) + f" with {steps} steps and K={data['K']}\033[00m")

def timing_comparison():
    pass



# test_broadcast_display()

# print("\nSingle test")
test_single_broadcast(Position(50, 50), Position(20, 0))

# thorough_test_broadcast()

# test_multi_broadcast()

# num_defenders_random_test(7)

# multi_step_line_test(4)

