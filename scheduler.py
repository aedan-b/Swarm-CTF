from defender import Defender_Metric, Defender_Topo
from attacker import Attacker
from position import Position
from world import World
from message_grid import MessageGrid
from math import pi, cos, sin, tau
import random

import json
import argparse
from pathlib import Path
parser = argparse.ArgumentParser()
parser.add_argument("--config", default="setup.json", help="Path to simulation configuration")
args = parser.parse_args()
config_path = Path(__file__).parent / args.config
with open(config_path, "r") as f:
    data = json.load(f)

def spawn_atk(id, world, rng, pad = 5.0):
	min_radius = data["size"]/2 * 0.8
	max_radius = data["size"]/2 * 0.9
	theta = rng.uniform(0, 2 * pi)
	radius = rng.uniform(min_radius, max_radius)
	x = world.flag.x + radius * cos(theta)
	y = world.flag.y + radius * sin(theta)
	return Attacker(id, Position(x,y))

def spawn_def(id, world, rng, pad = 5.0, topological = False):
	min_radius = data["size"]/2 * 0.1
	max_radius = data["size"]/2 * 0.2
	theta = rng.uniform(0, 2 * pi)
	radius = rng.uniform(min_radius, max_radius)
	x = world.flag.x + radius * cos(theta)
	y = world.flag.y + radius * sin(theta)
	if topological:
		return Defender_Topo(id, Position(x,y))
	else:
		return Defender_Metric(id, Position(x,y))

def scheduler(flag, obstacles, topological = False):
	history_def = []
	history_atk = []
	rng = random.Random(data["seed"])
	world = World(Position(flag[0],flag[1]), obstacles)
	attackers = [spawn_atk(i, world, rng) for i in range(data["num_attackers"])]
	defenders = [spawn_def(i, world, rng, topological=topological) for i in range(data["num_defenders"])]
	dead = []
	game_over = False
	history_def.append([agent.pos for agent in defenders])
	history_atk.append([agent.pos for agent in attackers])

	if topological:
		for i in range(data["max_frames"]):
			step_def = []
			step_atk = []
			for agent in defenders:
				agent.sense(attackers, world)
				agent.read()
			for agent in defenders:
				agent.pull(defenders, world)
				agent.declareAction(defenders, world)
				
			for agent in attackers:
				agent.declareAction(i, defenders, world)
			for agent in defenders:
				agent.move(world)
				step_def.append(Position(agent.pos.x,agent.pos.y))
				agent.inbox = agent.incoming_inbox
				agent.incoming_inbox = []
				agent.clear()
			for agent in attackers:
				agent.move(world)
				for deff in defenders:
					if world.distance2(agent.pos, deff.pos) < data["agent_radius"]*data["agent_radius"]:
						dead.append(agent)
						if len(dead) == len(attackers): game_over = True
						agent.pos = Position(-9999,-9999) #graveyard workaround
				if world.distance2(agent.pos, world.flag) < (data["agent_radius"]+data["flag_radius"])*(data["agent_radius"]+data["flag_radius"]):
					game_over = True
				step_atk.append(Position(agent.pos.x,agent.pos.y))
			#NEED check for game end
			history_def.append(step_def)
			history_atk.append(step_atk)
			if game_over: break

	else:
		mess_grid = MessageGrid()

		for i in range(data["max_frames"]):
			step_def = []
			step_atk = []
			for agent in defenders:
				agent.sense(attackers, world)
				agent.broadcast_messages(mess_grid)
				agent.messages = []
			for agent in defenders:
				agent.read_messages(mess_grid)
				agent.declareAction(defenders, world)
			mess_grid.clear()

			for agent in attackers:
				agent.declareAction(i, defenders, world)
			for agent in defenders:
				agent.move(world)
				agent.enemy_positions = []
				agent.known_threats = []
				step_def.append(Position(agent.pos.x,agent.pos.y))
				
			for agent in attackers:
				agent.move(world)
				for deff in defenders:
					if world.distance2(agent.pos, deff.pos) < data["agent_radius"]*data["agent_radius"]:
						dead.append(agent)
						if len(dead) == len(attackers): game_over = True
						agent.pos = Position(-9999,-9999) #graveyard workaround
				if world.distance2(agent.pos, world.flag) < (data["agent_radius"]+data["flag_radius"])*(data["agent_radius"]+data["flag_radius"]):
					game_over = True
				step_atk.append(Position(agent.pos.x,agent.pos.y))
			#NEED check for game end
			history_def.append(step_def)
			history_atk.append(step_atk)
			if game_over: break
	return [history_def, history_atk]

	


def printAgents(agents):
	print("[")
	print("\n".join(f"  {agent}" for agent in agents))
	print("]")