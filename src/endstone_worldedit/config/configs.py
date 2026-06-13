import os
from ruamel.yaml import YAML

DEFAULT_BLOCK_TRANSLATION_MAP = {
    "cobblestone_stairs": "stone_stairs",
    "rooted_dirt": "dirt",
    "flowering_azalea_leaves": "azalea_leaves_flowered",
    "slime_block": "slime",
    "sugar_cane": "reeds",
    "small_dripleaf": "small_dripleaf_block",
    "magma_block": "magma",
    "lily_pad": "waterlily",
    "dead_bush": "deadbush",
    "snow_block": "snow",
    "dirt_path": "grass_path",
    "jack_o_lantern": "lit_pumpkin",
    "melon": "melon_block",
    "end_stone_bricks": "end_bricks",
    "end_stone_brick_stairs": "end_brick_stairs",
    "prismarine_brick_stairs": "prismarine_stairs",
    "nether_bricks": "nether_brick",
    "bricks": "brick_block",
    "red_nether_bricks": "red_nether_brick",
    "note_block": "noteblock",
    "cobweb": "web",
    "nether_quartz_ore": "quartz_ore",
    "waxed_copper_block": "copper_block",
    "repeater": "unpowered_repeater",
    "comparator": "unpowered_comparator",
    "powered_rail": "golden_rail",
    "beetroots": "beetroot",
    "oak_door": "wooden_door",
    "oak_trapdoor": "trapdoor",
    "oak_fence": "fence",
    "oak_fence_gate": "fence_gate",
    "oak_button": "wooden_button",
    "oak_pressure_plate": "wooden_pressure_plate",
    "oak_sign": "standing_sign",
    "oak_wall_sign": "wall_sign",
    "warped_sign": "standing_sign",
    "warped_wall_sign": "wall_sign",
    "crimson_sign": "standing_sign",
    "crimson_wall_sign": "wall_sign",
    "bamboo_sign": "standing_sign",
    "bamboo_wall_sign": "wall_sign",
    "cherry_sign": "standing_sign",
    "cherry_wall_sign": "wall_sign",
    "mangrove_sign": "standing_sign",
    "mangrove_wall_sign": "wall_sign",
    "jungle_sign": "standing_sign",
    "jungle_wall_sign": "wall_sign",
    "acacia_sign": "standing_sign",
    "acacia_wall_sign": "wall_sign",
    "dark_oak_sign": "standing_sign",
    "dark_oak_wall_sign": "wall_sign",
    "birch_sign": "standing_sign",
    "birch_wall_sign": "wall_sign",
    "spruce_sign": "standing_sign",
    "spruce_wall_sign": "wall_sign",
    "oak_wall_hanging_sign": "wall_sign",
    "terracotta": "hardened_clay",
    "light_gray_glazed_terracotta": "light_gray_concrete",
    "dark_oak_standing_sign": "standing_sign",
    "sign": "standing_sign",
}

DEFAULT_CONFIG = {
    "async-threshold": 5000,
    "particle-type": "minecraft:endrod",
    "particle-density-step": 5,
    "schematic-path": "plugins/WorldEdit/schematics",
    "mcstructures-path": "plugins/WorldEdit/mcstructures",
    "block_translation_map": DEFAULT_BLOCK_TRANSLATION_MAP
}

def load_plugin_config(config_path: str = "plugins/WorldEdit/config.yml") -> dict:
    yaml = YAML()
    yaml.indent(mapping=4, sequence=4, offset=2)
    
    if not os.path.exists(config_path):
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        config = DEFAULT_CONFIG
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f)
    else:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.load(f)
            if config is None:
                config = DEFAULT_CONFIG
    
    return config
