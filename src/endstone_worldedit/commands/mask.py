from endstone.nbt import StringTag, CompoundTag
from endstone_worldedit.utils import command_executor

command = {
    "mask": {
        "description": "Sets a mask for the current brush, replacing only the specified block.",
        "usages": ["/mask <block: block>", "/mask none"],
        "permissions": ["worldedit.command.mask"]
    }
}

@command_executor("mask")
def handler(plugin, sender, args):
    item = sender.inventory.item_in_main_hand
    if not item or not item.nbt or "worldedit" not in item.nbt or item.nbt["worldedit"].value != "brush":
        sender.send_message("You must be holding a brush item.")
        return False

    if len(args) < 1:
        sender.send_message("Usage: /mask <block> or /mask none")
        return False

    mask_type = args[0].lower()
    brush_data = item.nbt["brush"]
    if mask_type == "none":
        new_mask = StringTag("none")
        lore_mask = "none"
        msg = "Mask removed from current brush."
    else:
        new_mask = StringTag(f"minecraft:{mask_type}")
        lore_mask = mask_type
        msg = f"Brush mask set to {mask_type}."

    new_brush = CompoundTag({
        "type": brush_data["type"],
        "radius": brush_data["radius"],
        "block": brush_data["block"],
        "hollow": brush_data["hollow"],
        "mask": new_mask
    })
    if "height" in brush_data:
        new_brush["height"] = brush_data["height"]

    height_str = ""
    if "height" in brush_data:
        height_str = str(brush_data["height"].value)

    slot = sender.inventory.held_item_slot
    sender.inventory.set_item(slot, None)

    item.nbt = CompoundTag({
        "worldedit": StringTag("brush"),
        "brush": new_brush
    })

    meta = item.item_meta
    meta.display_name = f"§bBrush ({brush_data['type'].value})"
    lore = [
        f"§7Type: {brush_data['type'].value}",
        f"§7Radius: {brush_data['radius'].value}",
        f"§7Block: {brush_data['block'].value}",
        f"§7Hollow: {brush_data['hollow'].value}",
        f"§7Mask: {lore_mask}"
    ]
    if height_str:
        lore.insert(2, f"§7Height: {height_str}")
    meta.lore = lore
    item.set_item_meta(meta)
    sender.inventory.set_item(slot, item)
    sender.send_message(msg)
    return True