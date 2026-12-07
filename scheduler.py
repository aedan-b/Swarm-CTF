from Agents.defender_metric import Defender_Metric
from Agents.defender_topo import Defender_Topo
from Agents.attacker import Attacker
from Types.position import Position
from Types.world import World
from Types.message_grid import MessageGrid
from math import pi, cos, sin, tau
import random

def spawn_atk(config, id, world, rng, pad = 5.0):
	min_radius = config["size"]/2 * 0.8
	max_radius = config["size"]/2 * 0.9
	theta = rng.uniform(0, 2 * pi)
	radius = rng.uniform(min_radius, max_radius)
	x = world.flag.x + radius * cos(theta)
	y = world.flag.y + radius * sin(theta)
	return Attacker(config, id, Position(x,y))

def spawn_def(config, id, world, rng, pad = 5.0, topological = False):
	min_radius = config["size"]/2 * 0.1
	max_radius = config["size"]/2 * 0.2
	theta = rng.uniform(0, 2 * pi)
	radius = rng.uniform(min_radius, max_radius)
	x = world.flag.x + radius * cos(theta)
	y = world.flag.y + radius * sin(theta)
	if topological:
		return Defender_Topo(config, id, Position(x,y))
	else:
		return Defender_Metric(config, id, Position(x,y))

def scheduler(config, flag, obstacles, topological = False):
	history_def = []
	history_atk = []
	rng = random.Random(config["seed"])
	world = World(config, Position(flag[0],flag[1]), obstacles)
	attackers = [spawn_atk(config, i, world, rng) for i in range(config["num_attackers"])]
	defenders = [spawn_def(config, i, world, rng, topological=topological) for i in range(config["num_defenders"])]
	dead = []
	game_over = False
	history_def.append([agent.pos for agent in defenders])
	history_atk.append([agent.pos for agent in attackers])

	if topological:
		for i in range(config["max_frames"]):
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
					if world.distance2(agent.pos, deff.pos) < 4*config["agent_radius"]*config["agent_radius"]:
						dead.append(agent)
						if len(dead) == len(attackers): game_over = True
						agent.pos = Position(-9999,-9999) #graveyard workaround
				if world.distance2(agent.pos, world.flag) < (config["agent_radius"]+config["flag_radius"])*(config["agent_radius"]+config["flag_radius"]):
					game_over = True
				step_atk.append(Position(agent.pos.x,agent.pos.y))
			#NEED check for game end
			history_def.append(step_def)
			history_atk.append(step_atk)
			if game_over: break

	else:
		mess_grid = MessageGrid(config)

		for i in range(config["max_frames"]):
			step_def = []
			step_atk = []
			for agent in defenders:
				agent.sense(attackers, world)
				agent.broadcast_messages(mess_grid)
				agent.target_claims = {}
			for agent in defenders:
				agent.read_messages(mess_grid)
				agent.declareAction(defenders, world)
			mess_grid.clear()

			for agent in attackers:
				agent.declareAction(i, defenders, world)
			for agent in defenders:
				agent.move(world)
				agent.known_threats = []
				step_def.append(Position(agent.pos.x,agent.pos.y))
				# agent.clear()
				
			for agent in attackers:
				agent.move(world)
				for deff in defenders:
					if world.distance2(agent.pos, deff.pos) < 4*config["agent_radius"]*config["agent_radius"]:
						dead.append(agent)
						if len(dead) == len(attackers): game_over = True
						agent.pos = Position(-9999,-9999) #graveyard workaround
				if world.distance2(agent.pos, world.flag) < (config["agent_radius"]+config["flag_radius"])*(config["agent_radius"]+config["flag_radius"]):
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