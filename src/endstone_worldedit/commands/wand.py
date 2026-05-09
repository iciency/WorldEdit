from endstone.inventory import ItemStack
from endstone_worldedit.utils import command_executor
from endstone.nbt import StringTag, CompoundTag

command = {
    "wand": {
        "description": "Gives the user the wand tool.",
        "usage": "/wand",
        "aliases": ["w"],
        "permissions": ["worldedit.command.wand"]
    }
}

@command_executor("wand")
def handler(plugin, sender, args):
    wand_item = ItemStack("minecraft:wooden_axe")
    # Fixed wand item, using NBT to enfoce the item to be a wand tool and prevent using normal wooden axe as a wand tool
    meta = wand_item.item_meta
    meta.display_name = "§bWand Tool"
    meta.lore = ["§7Left-click to set pos1", "§7Right-click to set pos2"]
    wand_item.set_item_meta(meta)
    nbt = CompoundTag({"worldedit": StringTag("wand")})
    wand_item.nbt = nbt
    plugin.logger.error(str(wand_item.nbt))
    sender.inventory.add_item(wand_item)
    sender.send_message("You have been given a wand tool.")
    return True