import os
import nbtlib
import numpy as np
from endstone_worldedit.utils import command_executor

class MCStructureReader:
    def __init__(self, file_path):
        self.nbt_file = nbtlib.load(file_path, byteorder='little')
        if "" in self.nbt_file.keys():
            self.nbt_file = self.nbt_file[""]
        self.blocks_raw = np.array(list(map(int, self.nbt_file["structure"]["block_indices"][0])))
        self.size = np.array(list(map(int, self.nbt_file["size"])))
        self.palette = self.nbt_file["structure"]["palette"]["default"]["block_palette"]
        self.origin = np.array(list(map(int, self.nbt_file["structure_world_origin"])))
        self._process_blockmap()
    
    def _process_blockmap(self):
        index_of_air = 0
        for i in range(len(self.palette)):
            if self.palette[i]["name"] == "minecraft:air":
                index_of_air = i
                break
        self.cube = self.blocks_raw.copy()
        self.cube = self.cube + 1
        self.palette = [{"name": "minecraft:air", "states": {}}] + list(self.palette)
        self.cube[self.cube == index_of_air + 1] = 0
        width, height, length = int(self.size[0]), int(self.size[1]), int(self.size[2])
        self.cube = self.cube.reshape((width, height, length))
    
    def get_block(self, x, y, z):
        if x < 0 or y < 0 or z < 0:
            return None
        if x >= self.size[0] or y >= self.size[1] or z >= self.size[2]:
            return None
        palette_index = int(self.cube[x, y, z])
        if palette_index < 0 or palette_index >= len(self.palette):
            return None
        return self.palette[palette_index]
    
    def get_size(self):
        return self.size

command = {
    "mcs": {
        "description": "Loads a .mcstructure file.",
        "usages": [
            "/mcs load <name: string>",
            "/mcs list"
        ],
        "permissions": ["worldedit.command.mcstructure"]
    }
}

@command_executor("mcs")
def handler(plugin, sender, args):
    if len(args) < 1:
        sender.send_message("Usage: /mcs <load|list> [name]")
        return False

    sub_command = args[0].lower()
    mcstructures_path = plugin.plugin_config.get("mcstructures-path", "plugins/WorldEdit/mcstructures")

    if sub_command == "list":
        if not os.path.exists(mcstructures_path):
            sender.send_message("MCStructures directory not found.")
            return False
        files = [f.replace('.mcstructure', '') for f in os.listdir(mcstructures_path) if f.endswith('.mcstructure')]
        if not files:
            sender.send_message("No structures found.")
        else:
            sender.send_message("Available structures: " + ", ".join(files))
        return True

    if sub_command == "load":
        if len(args) < 2:
            sender.send_message("Usage: /mcs load <name>")
            return False

        name = args[1]
        file_path = os.path.join(mcstructures_path, f"{name}.mcstructure")

        if not os.path.exists(file_path):
            sender.send_message(f"Structure '{name}.mcstructure' not found.")
            return False

        try:
            reader = MCStructureReader(file_path)
        except Exception as e:
            sender.send_message(f"Error reading structure file: {e}")
            return False

        size = reader.get_size()
        width, height, length = int(size[0]), int(size[1]), int(size[2])

        player_uuid = sender.unique_id
        dimension = sender.dimension
        player_location = sender.location

        sender.send_message(f"Loading structure ({width}×{height}×{length})...")

        blocks_to_change = []
        for y in range(height):
            for z in range(length):
                for x in range(width):
                    block_info = reader.get_block(x, y, z)
                    if block_info is None:
                        continue

                    block_name = str(block_info['name'])
                    if block_name in ("minecraft:air", "minecraft:flowing_water", "minecraft:flowing_lava"):
                        continue

                    target_x = int(player_location.x) + x
                    target_y = int(player_location.y) + y
                    target_z = int(player_location.z) + z

                    states = {}
                    if 'states' in block_info:
                        for state_key, state_val in block_info['states'].items():
                            try:
                                states[state_key] = int(state_val)
                            except (TypeError, ValueError):
                                states[state_key] = str(state_val)

                    blocks_to_change.append((target_x, target_y, target_z, block_name, states))

        if not blocks_to_change:
            sender.send_message("Structure is empty or only contains air.")
            return True

        sender.send_message(f"Placing {len(blocks_to_change)} blocks...")

        dependent_blocks = [
            "flower", "sapling", "mushroom", "torch", "rail", "redstone_wire", "repeater", "comparator",
            "sign", "door", "lever", "button", "pressure_plate", "tripwire_hook", "tripwire", "banner"
        ]

        solid_pass = [b for b in blocks_to_change if not any(d in b[3] for d in dependent_blocks)]
        dependent_pass = [b for b in blocks_to_change if any(d in b[3] for d in dependent_blocks)]

        full_undo_entry = []
        for x, y, z, _, _ in blocks_to_change:
            try:
                old = dimension.get_block_at(x, y, z)
                full_undo_entry.append((x, y, z, str(old.type), old.data))
            except RuntimeError:
                continue

        if player_uuid not in plugin.undo_history:
            plugin.undo_history[player_uuid] = []
        plugin.undo_history[player_uuid].append(full_undo_entry)
        plugin.redo_history[player_uuid] = []

        def execute_pass(blocks_pass):
            for x, y, z, block_type, states in blocks_pass:
                try:
                    block = dimension.get_block_at(x, y, z)
                    block.set_type(block_type)
                    if states:
                        state_str = ",".join(f'"{k}":{v}' for k, v in states.items())
                        command = f"setblock {x} {y} {z} {block_type} [{state_str}]"
                        plugin.server.dispatch_command(plugin.silent_sender, command)
                except RuntimeError as e:
                    plugin.logger.error(f"Skipping block '{block_type}': {e}")
                    continue

        if len(blocks_to_change) > plugin.plugin_config["async-threshold"]:
            execute_pass(solid_pass)
            execute_pass(dependent_pass)
        else:
            execute_pass(solid_pass)
            execute_pass(dependent_pass)

        sender.send_message(f"Operation complete ({len(blocks_to_change)} blocks affected).")
        return True

    sender.send_message(f"Unknown sub-command '{sub_command}'. Use load or list.")
    return False