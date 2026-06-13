import os
import nbtlib
from endstone_worldedit.utils import command_executor

# Blocks that should not be placed due to safety or admin-only restrictions
BLOCKED_BLOCKS = {
    "minecraft:command_block",
    "minecraft:chain_command_block",
    "minecraft:repeating_command_block",
    "minecraft:structure_block",
    "minecraft:structure_void",
    "minecraft:allow",
    "minecraft:deny",
    "minecraft:border_block",
    "minecraft:bedrock",
    "minecraft:barrier",
    "minecraft:end_portal_frame",
    "minecraft:end_portal",
    "minecraft:portal",
    "minecraft:end_gateway",
    "minecraft:reserved6",
    "minecraft:jigsaw",
    "minecraft:flowing_lava",
}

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
        if ".." in name or "/" in name or "\\" in name:
            sender.send_message("Invalid structure name.")
            return False
        file_path = os.path.join(mcstructures_path, f"{name}.mcstructure")
        if not os.path.exists(file_path):
            sender.send_message(f"Structure '{name}.mcstructure' not found.")
            return False

        try:
            nbt_file = nbtlib.load(file_path, byteorder='little')
            if "" in nbt_file.keys():
                nbt_file = nbt_file[""]
            blocks_raw = list(map(int, nbt_file["structure"]["block_indices"][0]))
            size = list(map(int, nbt_file["size"]))
            palette = nbt_file["structure"]["palette"]["default"]["block_palette"]
        except Exception as e:
            sender.send_message(f"Error reading structure file: {e}")
            return False

        width, height, length = int(size[0]), int(size[1]), int(size[2])
        player_uuid = sender.unique_id
        dimension = sender.dimension
        player_location = sender.location
        sender.send_message(f"Loading structure ({width}x{height}x{length})...")
        blocks_to_change = []
        for y in range(height):
            for z in range(length):
                for x in range(width):
                    idx = (x * height + y) * length + z
                    if idx < 0 or idx >= len(blocks_raw):
                        continue
                    palette_index = blocks_raw[idx]
                    if palette_index < 0 or palette_index >= len(palette):
                        continue
                    block_info = palette[palette_index]
                    
                    block_name = str(block_info['name'])
                    if block_name in ("minecraft:air", "minecraft:flowing_water", "minecraft:flowing_lava"):
                        continue
                    if block_name in BLOCKED_BLOCKS:
                        continue
                    target_x = int(player_location.x) + x
                    target_y = int(player_location.y) + y
                    target_z = int(player_location.z) + z
                    states = {}
                    if 'states' in block_info:
                        for state_key, state_val in block_info['states'].items():
                            key_str = str(state_key)
                            if "_bit" in key_str:
                                states[key_str] = bool(int(state_val))
                            else:
                                try:
                                    states[key_str] = int(state_val)
                                except (TypeError, ValueError):
                                    states[key_str] = str(state_val)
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

        total_blocks = len(blocks_to_change)
        if total_blocks > plugin.plugin_config.get("async-threshold", 5000):
            ordered_blocks = solid_pass + dependent_pass
            async_blocks = []
            for x, y, z, block_type, states in ordered_blocks:
                try:
                    bd = plugin.server.create_block_data(block_type, block_states=states)
                    async_blocks.append((x, y, z, block_type, bd))
                except Exception as e:
                    plugin.logger.error(f"Failed to create block data for {block_type}: {e}")
            
            plugin.tasks[player_uuid] = {"dimension": dimension, "blocks": async_blocks}
            sender.send_message(f"Starting async operation for {total_blocks} blocks...")
        else:
            def execute_pass(blocks_pass):
                for x, y, z, block_type, states in blocks_pass:
                    try:
                        block = dimension.get_block_at(x, y, z)
                        bd = plugin.server.create_block_data(block_type, block_states=states)
                        block.set_type(block_type)
                        block.set_data(bd)
                    except Exception as e:
                        plugin.logger.error(f"Failed block {block_type}: {e}")
                        continue
            execute_pass(solid_pass)
            execute_pass(dependent_pass)

        sender.send_message(f"Operation complete ({len(blocks_to_change)} blocks affected).")
        return True

    sender.send_message(f"Unknown sub-command '{sub_command}'. Use load or list.")
    return False
