from endstone_worldedit.utils import command_executor
from endstone.block import BlockFace

command = {
    "stack": {
        "description": "Clone the selected area to the direction you are looking.",
        "usages": ["/stack [count: int]"],
        "permissions": ["worldedit.command.stack"]
    }
}

@command_executor("stack", selection_required=True)
def handler(plugin, sender, args):
    player_uuid = sender.unique_id
    pos1 = plugin.selections[player_uuid]['pos1']
    pos2 = plugin.selections[player_uuid]['pos2']
    dimension = sender.dimension
    count = 1
    if args:
        try:
            count = int(args[0])
            if count < 1:
                sender.send_message("Count must be a positive integer.")
                return False
        except ValueError:
            sender.send_message("Invalid count. Usage: /stack [count]")
            return False
    yaw = sender.location.yaw % 360
    if 315 <= yaw or yaw < 45:
        direction = BlockFace.SOUTH
    elif 45 <= yaw < 135:
        direction = BlockFace.WEST
    elif 135 <= yaw < 225:
        direction = BlockFace.NORTH
    elif 225 <= yaw < 315:
        direction = BlockFace.EAST
    else:
        direction = BlockFace.SOUTH
    undo_entry = []
    plugin.redo_history[player_uuid] = []
    min_x, max_x = min(pos1[0], pos2[0]), max(pos1[0], pos2[0])
    min_y, max_y = min(pos1[1], pos2[1]), max(pos1[1], pos2[1])
    min_z, max_z = min(pos1[2], pos2[2]), max(pos1[2], pos2[2])
    width = max_x - min_x + 1
    length = max_z - min_z + 1
    height = max_y - min_y + 1
    original_blocks = []
    for x in range(int(min_x), int(max_x) + 1):
        for y in range(int(min_y), int(max_y) + 1):
            for z in range(int(min_z), int(max_z) + 1):
                block = dimension.get_block_at(x, y, z)
                original_blocks.append((x, y, z, block.type, block.data))

    if direction == BlockFace.NORTH:
        offset = (0, 0, -length)
    elif direction == BlockFace.SOUTH:
        offset = (0, 0, length)
    elif direction == BlockFace.WEST:
        offset = (-width, 0, 0)
    elif direction == BlockFace.EAST:
        offset = (width, 0, 0)
    else:
        sender.send_message("Unsupported direction.")
        return False
    blocks_to_change = []
    for i in range(1, count + 1):
        for x, y, z, block_type, block_data in original_blocks:
            new_x = x + offset[0] * i
            new_y = y + offset[1] * i
            new_z = z + offset[2] * i
            blocks_to_change.append((new_x, new_y, new_z, block_type, block_data))
    for new_x, new_y, new_z, _, _ in blocks_to_change:
        try:
            block = dimension.get_block_at(new_x, new_y, new_z)
            undo_entry.append((new_x, new_y, new_z, block.type, block.data))
        except RuntimeError:
            sender.send_message(f"§cStack would place blocks out of bounds. Aborting.§r")
            return False
    affected_blocks = len(blocks_to_change)
    if player_uuid not in plugin.undo_history:
        plugin.undo_history[player_uuid] = []
    plugin.undo_history[player_uuid].append(undo_entry)
    if affected_blocks > plugin.plugin_config["async-threshold"]:
        plugin.tasks[player_uuid] = {
            "dimension": dimension,
            "blocks": blocks_to_change
        }
        sender.send_message(f"Starting async operation for {affected_blocks} blocks ({count} stacks)...")
    else:
        for x, y, z, block_type, block_data in blocks_to_change:
            block = dimension.get_block_at(x, y, z)
            block.set_type(block_type)
            if block_data is not None:
                block.set_data(block_data)
        sender.send_message(f"Operation complete ({affected_blocks} blocks affected, {count} stacks).")
    return True