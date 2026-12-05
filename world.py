from Types.position import Position
from math import hypot

import json
import argparse
from pathlib import Path
parser = argparse.ArgumentParser()
parser.add_argument("--config", default="setup.json", help="Path to simulation configuration")
args = parser.parse_args()
config_path = Path(__file__).parent / args.config
with open(config_path, "r") as f:
    data = json.load(f)

class World():
	def __init__(self, flag, obstacles):
		self.flag = flag
		self.obstacles = obstacles
		
	def validPos(self, position: Position, pad=data["agent_radius"]):
		x, y = position.x, position.y
		#Out of bounds
		if x < pad or x > data["size"]-pad:
			return False
		if y < pad or y > data["size"]-pad:
			return False
		for ob in self.obstacles:
			if ob["type"] == "circle":
				cx, cy = ob["center"]
				r = ob["radius"] + pad
				dx = x - cx
				dy = y - cy
				#compare squares of distance
				if dx*dx + dy*dy < r*r:
					return False
			elif ob["type"] == "rectangle":
				rx, ry, rw, rh = ob["rect"]
				dx = max(rx - x, 0, x - (rx + rw))
				dy = max(ry - y, 0, y - (ry + rh))
				#compare squares of distance
				if dx*dx + dy*dy < pad*pad:
					return False
		return True

	def distance2(self, observer, target):
		x1, y1 = observer.x, observer.y
		x2, y2 = target.x, target.y
		dx, dy = x2-x1, y2-y1
		return dx*dx + dy*dy

	def distance_to_flag(self, pos):
		return max(
			0,
			hypot(
					pos.x - self.flag.x,
					pos.y - self.flag.y
			) - data["flag_radius"] - data["agent_radius"]
		)
	
	def can_see(self, observer, target):
		x1, y1 = observer.x, observer.y
		x2, y2 = target.x, target.y
		dx, dy = x2-x1, y2-y1
		#distance
		if self.distance2(observer,target) > data["vision_radius"]*data["vision_radius"]:
			return False
		#obstacles
		for ob in self.obstacles:
			if ob["type"] == "circle":
				cx, cy = ob["center"]
				r = ob["radius"]

				length_sq = dx**2 + dy**2
				if length_sq == 0: continue

				t = ((cx - x1) * dx + (cy - y1) * dy) / length_sq
				t = max(0.0, min(1.0, t))

				closest_x = x1 + t * dx
				closest_y = y1 + t * dy

				if (cx-closest_x)*(cx-closest_x) + (cy - closest_y)*(cy - closest_y) < r*r:
					return False

			elif ob["type"] == "rectangle":
				rx, ry, rw, rh = ob["rect"]
				t_min, t_max = 0.0, 1.0

				for p, q in [
					(-dx, x1 - rx),
					( dx, rx + rw - x1),
					(-dy, y1 - ry),
					( dy, ry + rh - y1)
				]:
					if p == 0:
						if q < 0:
							break
					else:
						t = q / p
						if p < 0:
							t_min = max(t_min, t)
						else:
							t_max = min(t_max, t)
						if t_min > t_max:
							break
				else:
					return False
		return True