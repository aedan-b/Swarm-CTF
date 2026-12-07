import json

class MessageGrid():
	def __init__(self, config):
		self.config = config
		self.grid = [[[] for x in range(self.config["size"])] for y in range(self.config["size"])]
		

	def __str__(self):
		output = " " + "__"*self.config["size"] + " "

		for y in range(self.config["size"]):
			output += "\n|"
			for x in range(self.config["size"]):
				cell = self.grid[x][y]
				if cell:
					first_message = cell[0]
					first_id = first_message.sender_id
					color = self.__agent_color(first_id)
					output += f"\033[{color}m██\033[00m"
				else:
					output += "  "
			output += "|"

		output += "\n " + "‾‾"*self.config["size"] + " "
		return output


	def __agent_color(self, agent_id):
		num_colors = 7

		color_num = agent_id % num_colors

		return color_num + 91

	def clear(self):
		self.grid = [[[] for x in range(self.config["size"])] for y in range(self.config["size"])]