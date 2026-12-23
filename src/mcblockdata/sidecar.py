"""blockdata v2 サイドカー（独立支持面・生存条件・物理フラグ・世界観タグ）の抽出と検証。"""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files
from pathlib import Path
from typing import Any

from mcblockdata import __version__
from mcblockdata.generator import REPOSITORY, _commit

SIDECAR_SCHEMA_PATH = files("mcblockdata").joinpath("blockdata-v2-sidecar.schema.json")
SUPPORTED_VERSIONS = ("1.21.11", "26.1.2", "26.2", "26.3")
DIRECTIONS = ("up", "down", "north", "south", "east", "west")

_OPPOSITE_HORIZONTAL = {
    "north": "south",
    "south": "north",
    "east": "west",
    "west": "east",
}
_STAIR_LEFT = {
    "north": "west",
    "south": "east",
    "east": "north",
    "west": "south",
}
_STAIR_RIGHT = {
    "north": "east",
    "south": "west",
    "east": "south",
    "west": "north",
}

_TECHNICAL_INVISIBLE_PATHS = frozenset(
    {
        "air",
        "cave_air",
        "void_air",
        "barrier",
        "light",
        "structure_void",
        "structure_block",
        "jigsaw",
        "command_block",
        "chain_command_block",
        "repeating_command_block",
        "moving_piston",
        "piston_head",
        "test_block",
        "test_instance_block",
    }
)

_GRAVITY_PATHS = frozenset(
    {
        "sand",
        "red_sand",
        "gravel",
        "anvil",
        "chipped_anvil",
        "damaged_anvil",
        "dragon_egg",
        "suspicious_sand",
        "suspicious_gravel",
    }
)

_REPLACEABLE_PATHS = frozenset(
    {
        "air",
        "cave_air",
        "void_air",
        "water",
        "lava",
        "bubble_column",
        "structure_void",
        "light",
        "fire",
        "soul_fire",
        "short_grass",
        "tall_grass",
        "fern",
        "large_fern",
        "dead_bush",
        "bush",
        "short_dry_grass",
        "tall_dry_grass",
        "vine",
        "glow_lichen",
        "seagrass",
        "tall_seagrass",
        "nether_sprouts",
        "warped_roots",
        "crimson_roots",
        "hanging_roots",
        "leaf_litter",
        "resin_clump",
    }
)

_HAZARD_PATHS = frozenset(
    {
        "lava",
        "fire",
        "soul_fire",
        "magma_block",
        "tnt",
        "cactus",
        "sweet_berry_bush",
        "wither_rose",
        "powder_snow",
        "pointed_dripstone",
        "sulfur_spike",
        "potent_sulfur",
        "campfire",
        "soul_campfire",
    }
)

_END_FANTASY_EXACT = frozenset(
    {
        "end_stone",
        "end_stone_bricks",
        "end_stone_brick_stairs",
        "end_stone_brick_slab",
        "end_stone_brick_wall",
        "end_rod",
        "end_portal",
        "end_portal_frame",
        "end_gateway",
        "dragon_egg",
        "dragon_head",
        "dragon_wall_head",
        "shulker_box",
    }
)

_NETHER_EXACT = frozenset(
    {
        "netherrack",
        "nether_bricks",
        "cracked_nether_bricks",
        "chiseled_nether_bricks",
        "nether_brick_stairs",
        "nether_brick_slab",
        "nether_brick_wall",
        "nether_brick_fence",
        "red_nether_bricks",
        "red_nether_brick_stairs",
        "red_nether_brick_slab",
        "red_nether_brick_wall",
        "nether_wart",
        "nether_wart_block",
        "warped_wart_block",
        "nether_quartz_ore",
        "nether_gold_ore",
        "nether_sprouts",
        "nether_portal",
        "ancient_debris",
        "netherite_block",
        "basalt",
        "polished_basalt",
        "smooth_basalt",
        "crying_obsidian",
        "respawn_anchor",
        "glowstone",
        "shroomlight",
        "magma_block",
        "weeping_vines",
        "weeping_vines_plant",
        "twisting_vines",
        "twisting_vines_plant",
        "gilded_blackstone",
    }
)

_OVERWORLD_WOOD_SPECIES = (
    "oak",
    "spruce",
    "birch",
    "jungle",
    "acacia",
    "dark_oak",
    "mangrove",
    "cherry",
    "pale_oak",
    "poplar",
    "bamboo",
)

_RIGID_TOP_RIM_PATHS = frozenset(
    {
        "hopper",
        "cauldron",
        "water_cauldron",
        "lava_cauldron",
        "powder_snow_cauldron",
        "composter",
    }
)

_BOTTOM_FULL_ONLY_PATHS = frozenset(
    {
        "daylight_detector",
        "farmland",
        "dirt_path",
        "enchanting_table",
        "end_portal_frame",
        "stonecutter",
        "lectern",
        "sculk_sensor",
        "calibrated_sculk_sensor",
        "sculk_shrieker",
        "campfire",
        "soul_campfire",
    }
)

_FULL_SUPPORT_OVERRIDES = frozenset(
    {
        "soul_sand",
        "mud",
        "barrier",
    }
)

_NON_FULL_DECOR_PATHS = frozenset(
    {
        "torch",
        "wall_torch",
        "soul_torch",
        "soul_wall_torch",
        "redstone_torch",
        "redstone_wall_torch",
        "copper_torch",
        "copper_wall_torch",
        "lantern",
        "soul_lantern",
        "lever",
        "tripwire_hook",
        "ladder",
        "redstone_wire",
        "repeater",
        "comparator",
        "bell",
        "grindstone",
        "brewing_stand",
        "cake",
        "flower_pot",
        "chest",
        "trapped_chest",
        "ender_chest",
        "anvil",
        "chipped_anvil",
        "damaged_anvil",
        "cobweb",
        "amethyst_cluster",
        "small_amethyst_bud",
        "medium_amethyst_bud",
        "large_amethyst_bud",
        "pointed_dripstone",
        "sulfur_spike",
        "turtle_egg",
        "sniffer_egg",
        "frogspawn",
        "sea_pickle",
        "conduit",
        "dragon_egg",
        "heavy_core",
        "decorated_pot",
        "cactus",
        "bamboo",
        "bamboo_sapling",
        "chorus_plant",
        "chorus_flower",
        "sculk_vein",
        "glow_lichen",
        "vine",
        "weeping_vines",
        "weeping_vines_plant",
        "twisting_vines",
        "twisting_vines_plant",
        "cave_vines",
        "cave_vines_plant",
        "piston_head",
        "moving_piston",
        "end_portal",
        "nether_portal",
        "end_gateway",
        "fire",
        "soul_fire",
        "bubble_column",
        "sweet_berry_bush",
        "sugar_cane",
        "cocoa",
        "nether_wart",
        "wheat",
        "carrots",
        "potatoes",
        "beetroots",
        "melon_stem",
        "pumpkin_stem",
        "attached_melon_stem",
        "attached_pumpkin_stem",
        "torchflower_crop",
        "pitcher_crop",
        "kelp",
        "kelp_plant",
        "seagrass",
        "tall_seagrass",
        "lily_pad",
        "dead_bush",
        "short_grass",
        "tall_grass",
        "fern",
        "large_fern",
        "short_dry_grass",
        "tall_dry_grass",
        "bush",
        "firefly_bush",
        "leaf_litter",
        "pink_petals",
        "wildflowers",
        "clover",
        "resin_clump",
        "hanging_roots",
        "nether_sprouts",
        "crimson_roots",
        "warped_roots",
        "crimson_fungus",
        "warped_fungus",
        "brown_mushroom",
        "red_mushroom",
        "shelf_mushroom",
        "red_shrub",
        "golden_dandelion",
        "wither_rose",
        "sunflower",
        "lilac",
        "rose_bush",
        "peony",
        "pitcher_plant",
        "small_dripleaf",
        "big_dripleaf",
        "big_dripleaf_stem",
        "spore_blossom",
        "azalea",
        "flowering_azalea",
        "moss_carpet",
        "pale_moss_carpet",
        "pale_hanging_moss",
        "eyeblossom",
        "open_eyeblossom",
        "closed_eyeblossom",
        "cactus_flower",
    }
)


def sha256_file(path: Path) -> str:
    """ファイルの SHA-256（小文字16進64桁）を返す。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_sidecar(
    base_data: dict[str, Any],
    base_sha256: str,
    commit: str | None = None,
) -> dict[str, Any]:
    """v1 blockdata 辞書と SHA-256 から v2 サイドカー辞書を生成する。"""
    resolved_commit = commit if commit is not None else _commit()
    blocks: dict[str, Any] = {}
    for block_id in sorted(base_data["blocks"]):
        block = base_data["blocks"][block_id]
        blocks[block_id] = _extract_block_sidecar(block_id, block)

    sidecar: dict[str, Any] = {
        "formatVersion": 1,
        "minecraftVersion": base_data["minecraftVersion"],
        "dataVersion": base_data["dataVersion"],
        "baseBlockdataSha256": base_sha256,
        "generator": {
            "repository": REPOSITORY,
            "version": __version__,
            "commit": resolved_commit,
        },
        "blocks": blocks,
    }
    validate_sidecar(sidecar, base_data=base_data, base_sha256=base_sha256)
    return sidecar


def build_sidecar_from_file(
    blockdata_path: Path,
    output_dir: Path = Path("dist"),
    commit: str | None = None,
) -> tuple[dict[str, Any], Path]:
    """v1 blockdata JSON ファイルからサイドカーを生成・検証し、LF 改行で書き出す。"""
    base_sha256 = sha256_file(blockdata_path)
    base_data = json.loads(blockdata_path.read_text(encoding="utf-8"))
    sidecar = build_sidecar(base_data, base_sha256=base_sha256, commit=commit)
    version = base_data["minecraftVersion"]
    output_path = output_dir / f"blockdata-v2-sidecar-{version}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(sidecar, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return sidecar, output_path


def build_sidecars_for_directory(
    blockdata_dir: Path,
    output_dir: Path = Path("dist"),
    versions: tuple[str, ...] = SUPPORTED_VERSIONS,
    commit: str | None = None,
) -> dict[str, tuple[dict[str, Any], Path]]:
    """指定ディレクトリ内の全対象版 v1 blockdata からサイドカーを一括生成する。"""
    results: dict[str, tuple[dict[str, Any], Path]] = {}
    for version in versions:
        source = blockdata_dir / f"blockdata-{version}.json"
        if not source.is_file():
            raise FileNotFoundError(f"v1 blockdata が見つかりません: {source}")
        results[version] = build_sidecar_from_file(source, output_dir=output_dir, commit=commit)
    return results


def validate_sidecar(
    sidecar: dict[str, Any],
    base_data: dict[str, Any] | None = None,
    base_sha256: str | None = None,
) -> None:
    """v2 サイドカーのスキーマと v1 blockdata との整合性を検証する。"""
    from jsonschema import Draft202012Validator, ValidationError

    schema = json.loads(SIDECAR_SCHEMA_PATH.read_text(encoding="utf-8"))
    try:
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(sidecar)
    except ValidationError as exc:
        raise ValueError(f"blockdata v2 sidecar schema検証に失敗しました: {exc.message}") from exc

    if base_sha256 is not None and sidecar["baseBlockdataSha256"] != base_sha256:
        raise ValueError(
            "baseBlockdataSha256 が対応 v1 blockdata と一致しません: "
            f"expected={base_sha256}, actual={sidecar['baseBlockdataSha256']}"
        )

    if base_data is not None:
        if sidecar["minecraftVersion"] != base_data["minecraftVersion"]:
            raise ValueError("minecraftVersion が v1 blockdata と一致しません")
        if sidecar["dataVersion"] != base_data["dataVersion"]:
            raise ValueError("dataVersion が v1 blockdata と一致しません")
        base_ids = set(base_data["blocks"])
        sidecar_ids = set(sidecar["blocks"])
        if base_ids != sidecar_ids:
            missing = sorted(base_ids - sidecar_ids)[:5]
            extra = sorted(sidecar_ids - base_ids)[:5]
            raise ValueError(
                f"blocks のキー集合が v1 と一致しません（missing={missing}, extra={extra}）"
            )

    for block_id, entry in sidecar["blocks"].items():
        props = base_data["blocks"][block_id]["properties"] if base_data is not None else None
        profiles = entry["supportProfiles"]
        if not any(not profile["when"] for profile in profiles):
            raise ValueError(
                f"{block_id}: supportProfiles に既定フォールバック(when={{}})がありません"
            )
        if props is not None:
            for profile in profiles:
                _validate_when(block_id, "supportProfiles", profile["when"], props)

        survival = entry["survivalRule"]
        if survival["kind"] == "unknown" and survival["verificationStatus"] != "unknown":
            raise ValueError(
                f"{block_id}: survivalRule.kind='unknown' は verificationStatus='unknown' 必須です"
            )
        if survival["verificationStatus"] in {"unknown", "partial"} and not survival.get(
            "unverifiedReasons"
        ):
            raise ValueError(
                f"{block_id}: 未検証/部分検証の survivalRule に unverifiedReasons がありません"
            )
        for rule in survival.get("whenRules", []):
            if rule["kind"] == "unknown" and rule["verificationStatus"] != "unknown":
                raise ValueError(
                    f"{block_id}: whenRules の kind='unknown' は "
                    "verificationStatus='unknown' 必須です"
                )
            if props is not None:
                _validate_when(block_id, "survivalRule.whenRules", rule["when"], props)

        _validate_physics_flags_consistency(block_id, entry["physicsFlags"])

        multi = entry.get("multiCell")
        if multi is not None and props is not None:
            part_prop = multi["partProperty"]
            allowed = props.get(part_prop, [])
            if multi["baseValue"] not in allowed or multi["partnerValue"] not in allowed:
                raise ValueError(
                    f"{block_id}: multiCell のプロパティ定義が v1 properties と一致しません"
                )


def _validate_when(
    block_id: str, field_name: str, when: dict[str, str], props: dict[str, list[str]]
) -> None:
    for name, value in when.items():
        if value not in props.get(name, []):
            raise ValueError(f"{block_id}: {field_name} の条件が実在しません: {name}={value}")


def _validate_physics_flags_consistency(block_id: str, pf: dict[str, Any]) -> None:
    expected: set[str] = set()
    if pf["gravity"]:
        expected.add("GRAVITY")
    if pf["needsPersistent"]:
        expected.add("NEEDS_PERSISTENT")
    if pf["multiblock"]:
        expected.add("MULTIBLOCK")
    if pf["autoConnect"]:
        expected.add("AUTO_CONNECT")
    if pf["waterloggable"]:
        expected.add("WATERLOGGABLE")
    if pf["replaceable"]:
        expected.add("REPLACEABLE")
    if pf["dynamicUnverified"] != "none":
        expected.add("DYNAMIC_UNVERIFIED")
    if set(pf["flags"]) != expected:
        raise ValueError(
            f"{block_id}: physicsFlags.flags がブール値と不整合です: "
            f"expected={sorted(expected)}, actual={pf['flags']}"
        )


def _extract_block_sidecar(block_id: str, block: dict[str, Any]) -> dict[str, Any]:
    path = block_id.partition(":")[2]
    props: dict[str, list[str]] = block.get("properties", {})
    shape: str = block["shape"]
    material: str = block["material"]

    multi_cell = _extract_multi_cell(path, shape, props)
    physics_flags = _extract_physics_flags(path, shape, props, multi_cell is not None)
    context_tags = _extract_context_tags(path, shape, material)
    support_profiles = _extract_support_profiles(path, shape, props, physics_flags["replaceable"])
    survival_rule = _extract_survival_rule(
        path, shape, props, physics_flags["gravity"], multi_cell
    )

    entry: dict[str, Any] = {
        "contextTags": context_tags,
        "physicsFlags": physics_flags,
        "supportProfiles": support_profiles,
        "survivalRule": survival_rule,
    }
    if multi_cell is not None:
        entry["multiCell"] = multi_cell
    return entry


def _extract_multi_cell(
    path: str, shape: str, props: dict[str, list[str]]
) -> dict[str, Any] | None:
    if shape == "door" and "half" in props and {"lower", "upper"}.issubset(props["half"]):
        return {
            "kind": "door",
            "partProperty": "half",
            "baseValue": "lower",
            "partnerValue": "upper",
            "offset": [0, 1, 0],
            "offsetFromFacing": False,
        }
    if path.endswith("_bed") and "part" in props and {"foot", "head"}.issubset(props["part"]):
        return {
            "kind": "bed",
            "partProperty": "part",
            "baseValue": "foot",
            "partnerValue": "head",
            "offsetFromFacing": True,
        }
    if (
        "half" in props
        and {"lower", "upper"}.issubset(props["half"])
        and shape != "door"
    ):
        return {
            "kind": "tall_plant",
            "partProperty": "half",
            "baseValue": "lower",
            "partnerValue": "upper",
            "offset": [0, 1, 0],
            "offsetFromFacing": False,
        }
    return None


def _extract_physics_flags(
    path: str,
    shape: str,
    props: dict[str, list[str]],
    is_multiblock: bool,
) -> dict[str, Any]:
    gravity = path in _GRAVITY_PATHS or path.endswith("_concrete_powder")
    needs_persistent = "persistent" in props
    waterloggable = "waterlogged" in props
    replaceable = path in _REPLACEABLE_PATHS

    auto_state_kind = "none"
    if shape == "stairs":
        auto_state_kind = "stairs"
    elif shape == "fence":
        auto_state_kind = "fence"
    elif shape == "wall":
        auto_state_kind = "wall"
    elif shape == "pane" or path == "iron_bars":
        auto_state_kind = "pane"
    elif needs_persistent:
        auto_state_kind = "leaves"
    elif shape == "door":
        auto_state_kind = "door"
    elif path.endswith("_bed") and "part" in props:
        auto_state_kind = "bed"
    elif is_multiblock:
        auto_state_kind = "tall_plant"
    elif shape == "rail":
        auto_state_kind = "rail"
    elif path == "redstone_wire":
        auto_state_kind = "redstone_wire"
    elif path in {"chest", "trapped_chest"}:
        auto_state_kind = "chest"

    auto_connect = auto_state_kind in {
        "stairs",
        "fence",
        "wall",
        "pane",
        "rail",
        "redstone_wire",
        "chest",
    }

    dynamic_unverified = _extract_dynamic_unverified(path, shape, props, needs_persistent)

    flags: list[str] = []
    if gravity:
        flags.append("GRAVITY")
    if needs_persistent:
        flags.append("NEEDS_PERSISTENT")
    if is_multiblock:
        flags.append("MULTIBLOCK")
    if auto_connect:
        flags.append("AUTO_CONNECT")
    if waterloggable:
        flags.append("WATERLOGGABLE")
    if replaceable:
        flags.append("REPLACEABLE")
    if dynamic_unverified != "none":
        flags.append("DYNAMIC_UNVERIFIED")

    return {
        "gravity": gravity,
        "needsPersistent": needs_persistent,
        "multiblock": is_multiblock,
        "autoConnect": auto_connect,
        "waterloggable": waterloggable,
        "replaceable": replaceable,
        "autoStateKind": auto_state_kind,
        "dynamicUnverified": dynamic_unverified,
        "flags": flags,
    }


def _extract_dynamic_unverified(
    path: str, shape: str, props: dict[str, list[str]], needs_persistent: bool
) -> str:
    if path in {"fire", "soul_fire"}:
        return "fire_spread"
    if path in {"ice", "frosted_ice"}:
        return "ice_melt"
    if shape == "fluid" or path == "bubble_column":
        return "fluid_flow"
    if needs_persistent:
        return "leaf_decay"
    if "age" in props or "stage" in props or path in {"farmland", "budding_amethyst"}:
        return "crop_growth"
    if path in {
        "redstone_wire",
        "repeater",
        "comparator",
        "observer",
        "daylight_detector",
        "piston",
        "sticky_piston",
        "dispenser",
        "dropper",
        "hopper",
        "crafter",
    }:
        return "redstone_power"
    if path in {"sculk_catalyst", "sculk_shrieker", "sculk_sensor", "calibrated_sculk_sensor"}:
        return "sculk_or_mob"
    return "none"


def _is_end_fantasy(path: str) -> bool:
    if path in _END_FANTASY_EXACT:
        return True
    return (
        path.startswith(("purpur_", "chorus_", "end_stone"))
        or path == "purpur_block"
        or path.endswith("_shulker_box")
    )


def _is_nether(path: str) -> bool:
    if path in _NETHER_EXACT:
        return True
    return (
        path.startswith(("crimson_", "warped_", "soul_", "blackstone", "polished_blackstone"))
        or "blackstone" in path
        or "nether_brick" in path
        or "netherrack" in path
    )


def _is_redstone_utility(path: str, shape: str) -> bool:
    if shape in {"button", "pressure_plate", "rail"}:
        return True
    if path.startswith("redstone_"):
        return True
    return path in {
        "repeater",
        "comparator",
        "piston",
        "sticky_piston",
        "observer",
        "dispenser",
        "dropper",
        "hopper",
        "lever",
        "daylight_detector",
        "tripwire",
        "tripwire_hook",
        "target",
        "sculk_sensor",
        "calibrated_sculk_sensor",
        "crafter",
        "lectern",
        "note_block",
        "jukebox",
        "trapped_chest",
        "lightning_rod",
        "tnt",
        "bell",
    }


def _extract_context_tags(path: str, shape: str, material: str) -> list[str]:
    tags: list[str] = []

    if path in _TECHNICAL_INVISIBLE_PATHS:
        tags.append("TECHNICAL_INVISIBLE")
        return tags

    is_end = _is_end_fantasy(path)
    is_nether = _is_nether(path)
    if is_end:
        tags.append("END_FANTASY")
    if is_nether:
        tags.append("NETHER")
    if path in _HAZARD_PATHS:
        tags.append("HAZARD_DYNAMIC")
    if _is_redstone_utility(path, shape):
        tags.append("REDSTONE_UTILITY")

    # Nether / End ブロックは通常建築・通常石材・通常木材から明確分離する
    if is_end or is_nether:
        return tags

    is_timber = _is_overworld_timber(path, material)
    is_processed_stone = _is_processed_stone(path, shape, material)
    is_plaster = _is_plaster(path, material)
    is_roof_tile = _is_roof_tile(path, shape)
    is_natural = _is_overworld_natural(path, shape, material)

    if is_processed_stone:
        tags.append("PROCESSED_STONE")
    if is_timber:
        tags.append("TIMBER")
    if is_plaster:
        tags.append("PLASTER")
    if is_roof_tile:
        tags.append("ROOF_TILE")
    if is_natural:
        tags.append("OVERWORLD_NATURAL")

    if (
        is_processed_stone
        or is_timber
        or is_plaster
        or is_roof_tile
        or shape
        in {
            "carpet",
            "pane",
            "door",
            "trapdoor",
            "fence",
            "fence_gate",
            "wall",
            "stairs",
            "slab",
            "sign",
            "hanging_sign",
        }
        or material in {"wool", "glass", "metal", "light", "brick", "concrete", "terracotta"}
    ):
        if "BUILDING_STANDARD" not in tags:
            tags.insert(0, "BUILDING_STANDARD")

    if not tags:
        fallback_tag = (
            "OVERWORLD_NATURAL"
            if material in {"plant", "soil", "sand", "liquid", "ice_snow", "ore"}
            else "BUILDING_STANDARD"
        )
        tags.append(fallback_tag)

    return tags


def _is_overworld_timber(path: str, material: str) -> bool:
    if path.endswith(("_leaves", "_sapling")):
        return False
    if path.startswith(tuple(f"{sp}_" for sp in _OVERWORLD_WOOD_SPECIES)):
        return True
    return material == "wood" and not path.startswith(("crimson_", "warped_"))


def _is_processed_stone(path: str, shape: str, material: str) -> bool:
    if material not in {"stone", "brick", "mineral"}:
        return False
    if any(
        token in path
        for token in (
            "brick",
            "cobble",
            "polished_",
            "cut_",
            "smooth_",
            "chiseled_",
            "pillar",
            "tiles",
            "sandstone",
            "prismarine",
            "quartz",
            "stone_stairs",
            "stone_slab",
        )
    ):
        return True
    return material == "stone" and shape in {"stairs", "slab", "wall"}


def _is_plaster(path: str, material: str) -> bool:
    if path.endswith("_concrete_powder"):
        return False
    if material in {"plaster", "concrete", "terracotta"}:
        return True
    return path in {"calcite", "quartz_block", "smooth_quartz", "bone_block", "snow_block"}


def _is_roof_tile(path: str, shape: str) -> bool:
    if "deepslate_tile" in path:
        return True
    if "cut_copper" in path or ("copper" in path and shape in {"stairs", "slab"}):
        return True
    if shape in {"stairs", "slab"} and any(
        token in path for token in ("brick", "prismarine", "terracotta", "tile", "cinnabar")
    ):
        return True
    return False


def _is_overworld_natural(path: str, shape: str, material: str) -> bool:
    if shape in {"plant", "fluid"}:
        return True
    if path.endswith(("_log", "_wood", "_leaves", "_sapling", "_ore")) or path.startswith("raw_"):
        return True
    if material in {"plant", "soil", "sand", "liquid", "ice_snow", "ore"}:
        return True
    return path in {
        "stone",
        "deepslate",
        "granite",
        "diorite",
        "andesite",
        "tuff",
        "calcite",
        "dripstone_block",
        "obsidian",
        "bedrock",
        "moss_block",
        "pale_moss_block",
        "clay",
        "amethyst_block",
        "budding_amethyst",
        "cinnabar",
        "sulfur",
    }


def _face(
    *,
    full: bool = False,
    center: bool = False,
    rigid: bool = False,
    carpet: bool = False,
) -> dict[str, bool]:
    return {
        "full": full,
        "center": center,
        "rigid": rigid,
        "carpetSupport": carpet,
    }


def _uniform_faces(
    *,
    full: bool = False,
    center: bool = False,
    rigid: bool = False,
    up_carpet: bool = False,
) -> dict[str, dict[str, bool]]:
    return {
        direction: _face(
            full=full,
            center=center,
            rigid=rigid,
            carpet=(up_carpet if direction == "up" else False),
        )
        for direction in DIRECTIONS
    }


def _extract_support_profiles(
    path: str,
    shape: str,
    props: dict[str, list[str]],
    replaceable: bool,
) -> list[dict[str, Any]]:
    # 1. 空気・流体・カーペット・不可視技術ブロック（barrier 除く）
    if path in _TECHNICAL_INVISIBLE_PATHS and path != "barrier":
        return [{"when": {}, "faces": _uniform_faces()}]
    if shape == "fluid" or path in {"bubble_column", "fire", "soul_fire"}:
        return [{"when": {}, "faces": _uniform_faces()}]
    if shape == "carpet" or path in {"moss_carpet", "pale_moss_carpet"}:
        return [{"when": {}, "faces": _uniform_faces(up_carpet=False)}]

    # 2. 糸（tripwire）: 全支持面 false だがカーペット保持フラグのみ true
    if path == "tripwire":
        return [{"when": {}, "faces": _uniform_faces(up_carpet=True)}]

    # 3. 葉ブロック: LeavesBlock.getBlockSupportShape() は Shapes.empty()
    if path.endswith("_leaves") or "persistent" in props:
        return [{"when": {}, "faces": _uniform_faces(up_carpet=True)}]

    # 4. 明示的フル支持オーバーライド（soul_sand, mud, barrier）
    if path in _FULL_SUPPORT_OVERRIDES:
        return [
            {
                "when": {},
                "faces": _uniform_faces(full=True, center=True, rigid=True, up_carpet=True),
            }
        ]

    # 5. 外周縁のみ rigid 支持（hopper, cauldron, composter）
    if path in _RIGID_TOP_RIM_PATHS:
        faces = _uniform_faces(up_carpet=True)
        faces["up"] = _face(full=False, center=False, rigid=True, carpet=True)
        if path == "hopper":
            faces["down"] = _face(full=False, center=True, rigid=False)
        else:
            faces["down"] = _face(full=True, center=True, rigid=True)
            if path == "composter":
                for side in ("north", "south", "east", "west"):
                    faces[side] = _face(full=True, center=True, rigid=True)
        return [{"when": {}, "faces": faces}]

    # 6. 底面のみフル支持の低身長ブロック（daylight_detector, farmland, dirt_path 等）
    if path in _BOTTOM_FULL_ONLY_PATHS:
        faces = _uniform_faces(up_carpet=True)
        faces["down"] = _face(full=True, center=True, rigid=True)
        return [{"when": {}, "faces": faces}]

    # 7. 柵（fence）: 上下面 center=true, full=false, rigid=false
    if shape == "fence":
        faces = _uniform_faces(up_carpet=True)
        faces["up"] = _face(full=False, center=True, rigid=False, carpet=True)
        faces["down"] = _face(full=False, center=True, rigid=False)
        return [{"when": {}, "faces": faces}]

    # 8. 塀（wall）: up=true のとき中央柱で上下面 center=true
    if shape == "wall":
        profiles: list[dict[str, Any]] = []
        if "up" in props and "true" in props["up"]:
            pillar = _uniform_faces(up_carpet=True)
            pillar["up"] = _face(full=False, center=True, rigid=False, carpet=True)
            pillar["down"] = _face(full=False, center=True, rigid=False)
            profiles.append({"when": {"up": "true"}, "faces": pillar})
        profiles.append({"when": {}, "faces": _uniform_faces(up_carpet=True)})
        return profiles

    # 9. ガラス板・鉄格子（pane / iron_bars）: 上下面 center=true
    if shape == "pane" or path == "iron_bars":
        faces = _uniform_faces(up_carpet=True)
        faces["up"] = _face(full=False, center=True, rigid=False, carpet=True)
        faces["down"] = _face(full=False, center=True, rigid=False)
        return [{"when": {}, "faces": faces}]

    # 10. ハーフブロック（slab）
    if shape == "slab":
        profiles = []
        if "type" in props:
            if "double" in props["type"]:
                profiles.append(
                    {
                        "when": {"type": "double"},
                        "faces": _uniform_faces(full=True, center=True, rigid=True, up_carpet=True),
                    }
                )
            if "top" in props["type"]:
                top_faces = _uniform_faces(up_carpet=True)
                top_faces["up"] = _face(full=True, center=True, rigid=True, carpet=True)
                profiles.append({"when": {"type": "top"}, "faces": top_faces})
        bottom_faces = _uniform_faces(up_carpet=True)
        bottom_faces["down"] = _face(full=True, center=True, rigid=True)
        profiles.append({"when": {}, "faces": bottom_faces})
        return profiles

    # 11. 階段（stairs）: half / facing / shape ごとの6面厳密支持
    if shape == "stairs":
        return _stair_support_profiles(props)

    # 12. トラップドア（trapdoor）: open / half / facing ごとの6面支持
    if shape == "trapdoor":
        return _trapdoor_support_profiles(props)

    # 13. 雪層（snow）: layers=8 のみ全6面フル、1..7 は底面のみフル
    if path == "snow" and "layers" in props:
        profiles = []
        if "8" in props["layers"]:
            profiles.append(
                {
                    "when": {"layers": "8"},
                    "faces": _uniform_faces(full=True, center=True, rigid=True, up_carpet=True),
                }
            )
        partial_faces = _uniform_faces(up_carpet=True)
        partial_faces["down"] = _face(full=True, center=True, rigid=True)
        profiles.append({"when": {}, "faces": partial_faces})
        return profiles

    # 14. 足場（scaffolding）
    if path == "scaffolding":
        profiles = []
        if "bottom" in props and "true" in props["bottom"]:
            both = _uniform_faces(up_carpet=True)
            both["up"] = _face(full=True, center=True, rigid=True, carpet=True)
            both["down"] = _face(full=True, center=True, rigid=True)
            profiles.append({"when": {"bottom": "true"}, "faces": both})
        top_only = _uniform_faces(up_carpet=True)
        top_only["up"] = _face(full=True, center=True, rigid=True, carpet=True)
        profiles.append({"when": {}, "faces": top_only})
        return profiles

    # 15. 鎖（chain / *_chain）
    if (path == "chain" or path.endswith("_chain")) and "axis" in props:
        profiles = []
        axis_map = {"y": ("up", "down"), "x": ("east", "west"), "z": ("north", "south")}
        for axis_val, pair in axis_map.items():
            if axis_val in props["axis"]:
                faces = _uniform_faces(up_carpet=True)
                for d in pair:
                    faces[d] = _face(
                        full=False, center=True, rigid=False, carpet=(d == "up")
                    )
                profiles.append({"when": {"axis": axis_val}, "faces": faces})
        profiles.append({"when": {}, "faces": _uniform_faces(up_carpet=True)})
        return profiles

    # 16. 避雷針・エンドロッド（center 支持）
    if path in {"lightning_rod", "end_rod"} and "facing" in props:
        profiles = []
        for facing_val, pair in (
            ("up", ("up", "down")),
            ("down", ("up", "down")),
            ("north", ("north", "south")),
            ("south", ("north", "south")),
            ("east", ("east", "west")),
            ("west", ("east", "west")),
        ):
            if facing_val in props["facing"]:
                faces = _uniform_faces(up_carpet=True)
                for d in pair:
                    faces[d] = _face(
                        full=False, center=True, rigid=False, carpet=(d == "up")
                    )
                profiles.append({"when": {"facing": facing_val}, "faces": faces})
        profiles.append({"when": {}, "faces": _uniform_faces(up_carpet=True)})
        return profiles

    # 17. 非フル形状・装飾・小道具・植物
    if (
        shape != "full"
        or path in _NON_FULL_DECOR_PATHS
        or path.startswith("potted_")
        or path.endswith(
            (
                "_bed",
                "_banner",
                "_wall_banner",
                "_head",
                "_wall_head",
                "_skull",
                "_wall_skull",
                "_candle",
                "_candle_cake",
                "_coral",
                "_coral_fan",
                "_wall_coral_fan",
                "_lantern",
                "_torch",
                "_wall_torch",
                "_bush",
            )
        )
    ):
        return [{"when": {}, "faces": _uniform_faces(up_carpet=(not replaceable))}]

    # 18. 通常のフル立方体ブロック
    return [
        {
            "when": {},
            "faces": _uniform_faces(full=True, center=True, rigid=True, up_carpet=True),
        }
    ]


def _stair_support_profiles(props: dict[str, list[str]]) -> list[dict[str, Any]]:
    profiles: list[dict[str, Any]] = []
    halves = props.get("half", [])
    facings = props.get("facing", [])
    shapes = props.get("shape", [])

    for half in halves:
        for facing in facings:
            if facing not in _OPPOSITE_HORIZONTAL:
                continue
            for stair_shape in shapes:
                faces = _uniform_faces(up_carpet=True)
                if half == "top":
                    faces["up"] = _face(full=True, center=True, rigid=True, carpet=True)
                else:
                    faces["down"] = _face(full=True, center=True, rigid=True)

                if stair_shape == "straight":
                    faces[facing] = _face(full=True, center=True, rigid=True)
                elif stair_shape == "inner_left":
                    faces[facing] = _face(full=True, center=True, rigid=True)
                    faces[_STAIR_LEFT[facing]] = _face(full=True, center=True, rigid=True)
                elif stair_shape == "inner_right":
                    faces[facing] = _face(full=True, center=True, rigid=True)
                    faces[_STAIR_RIGHT[facing]] = _face(full=True, center=True, rigid=True)
                # outer_left / outer_right は側面フル支持なし

                profiles.append(
                    {
                        "when": {"half": half, "facing": facing, "shape": stair_shape},
                        "faces": faces,
                    }
                )

    fallback = _uniform_faces(up_carpet=True)
    fallback["down"] = _face(full=True, center=True, rigid=True)
    profiles.append({"when": {}, "faces": fallback})
    return profiles


def _trapdoor_support_profiles(props: dict[str, list[str]]) -> list[dict[str, Any]]:
    profiles: list[dict[str, Any]] = []
    if "open" in props and "false" in props["open"] and "half" in props:
        if "top" in props["half"]:
            top_closed = _uniform_faces(up_carpet=True)
            top_closed["up"] = _face(full=True, center=True, rigid=True, carpet=True)
            profiles.append({"when": {"open": "false", "half": "top"}, "faces": top_closed})
        if "bottom" in props["half"]:
            bottom_closed = _uniform_faces(up_carpet=True)
            bottom_closed["down"] = _face(full=True, center=True, rigid=True)
            profiles.append({"when": {"open": "false", "half": "bottom"}, "faces": bottom_closed})

    if "open" in props and "true" in props["open"] and "facing" in props:
        for facing in props["facing"]:
            opp = _OPPOSITE_HORIZONTAL.get(facing)
            if opp is None:
                continue
            opened = _uniform_faces(up_carpet=True)
            opened[opp] = _face(full=True, center=True, rigid=True)
            profiles.append({"when": {"open": "true", "facing": facing}, "faces": opened})

    fallback = _uniform_faces(up_carpet=True)
    fallback["down"] = _face(full=True, center=True, rigid=True)
    profiles.append({"when": {}, "faces": fallback})
    return profiles


def _extract_survival_rule(
    path: str,
    shape: str,
    props: dict[str, list[str]],
    gravity: bool,
    multi_cell: dict[str, Any] | None,
) -> dict[str, Any]:
    # 1. カーペット系
    if shape == "carpet" or path in {"moss_carpet", "pale_moss_carpet"}:
        return {
            "kind": "carpet_like",
            "face": "down",
            "requiredSupport": "non_air_or_carpet_support",
            "verificationStatus": "verified",
        }

    # 2. 重力ブロック
    if gravity:
        return {
            "kind": "gravity",
            "face": "down",
            "requiredSupport": "non_replaceable",
            "verificationStatus": "verified",
        }

    # 3. 雪層
    if path == "snow":
        return {
            "kind": "snow_layer",
            "face": "down",
            "requiredSupport": "full",
            "verificationStatus": "partial",
            "unverifiedReasons": ["ice_and_barrier_exclusions"],
        }

    # 4. ドア（二体 + 下部 rigid 支持）
    if shape == "door" and multi_cell is not None:
        return {
            "kind": "multiblock_partner",
            "face": "down",
            "requiredSupport": "rigid",
            "verificationStatus": "verified",
            "whenRules": [
                {
                    "when": {"half": "lower"},
                    "kind": "solid_support",
                    "face": "down",
                    "requiredSupport": "rigid",
                    "verificationStatus": "verified",
                },
                {
                    "when": {"half": "upper"},
                    "kind": "multiblock_partner",
                    "face": "down",
                    "requiredSupport": "partner_block",
                    "verificationStatus": "verified",
                },
            ],
        }

    # 5. ベッド（二体）
    if multi_cell is not None and multi_cell["kind"] == "bed":
        return {
            "kind": "multiblock_partner",
            "requiredSupport": "partner_block",
            "verificationStatus": "verified",
        }

    # 6. レール・感圧板・レッドストーン系（下面 rigid 支持）
    if shape in {"rail", "pressure_plate"} or path in {
        "redstone_wire",
        "repeater",
        "comparator",
    }:
        return {
            "kind": "solid_support",
            "face": "down",
            "requiredSupport": "rigid",
            "verificationStatus": "verified",
        }

    # 7. 松明・壁松明
    if path in {"torch", "soul_torch", "redstone_torch", "copper_torch"}:
        return {
            "kind": "solid_support",
            "face": "down",
            "requiredSupport": "center",
            "verificationStatus": "verified",
        }
    if path in {"wall_torch", "soul_wall_torch", "redstone_wall_torch", "copper_wall_torch"}:
        return {
            "kind": "solid_support",
            "face": "facing_opposite",
            "requiredSupport": "full",
            "verificationStatus": "verified",
        }

    # 8. ランタン（hanging=true/false）
    if (path == "lantern" or path.endswith("_lantern")) and "hanging" in props:
        return {
            "kind": "solid_support",
            "face": "down",
            "requiredSupport": "center",
            "verificationStatus": "verified",
            "whenRules": [
                {
                    "when": {"hanging": "true"},
                    "kind": "solid_support",
                    "face": "up",
                    "requiredSupport": "center",
                    "verificationStatus": "verified",
                },
                {
                    "when": {"hanging": "false"},
                    "kind": "solid_support",
                    "face": "down",
                    "requiredSupport": "center",
                    "verificationStatus": "verified",
                },
            ],
        }

    # 9. ボタン・レバー（face=floor/ceiling/wall）
    if (shape == "button" or path == "lever") and "face" in props:
        when_rules: list[dict[str, Any]] = []
        for face_val, target_face in (
            ("floor", "down"),
            ("ceiling", "up"),
            ("wall", "facing_opposite"),
        ):
            if face_val in props["face"]:
                when_rules.append(
                    {
                        "when": {"face": face_val},
                        "kind": "solid_support",
                        "face": target_face,
                        "requiredSupport": "full",
                        "verificationStatus": "verified",
                    }
                )
        rule: dict[str, Any] = {
            "kind": "solid_support",
            "face": "attached",
            "requiredSupport": "full",
            "verificationStatus": "verified",
        }
        if when_rules:
            rule["whenRules"] = when_rules
        return rule

    # 10. 鐘（bell）
    if path == "bell" and "attachment" in props:
        when_rules = []
        for att_val, target_face in (
            ("floor", "down"),
            ("ceiling", "up"),
            ("single_wall", "facing_opposite"),
            ("double_wall", "facing_opposite"),
        ):
            if att_val in props["attachment"]:
                when_rules.append(
                    {
                        "when": {"attachment": att_val},
                        "kind": "solid_support",
                        "face": target_face,
                        "requiredSupport": "full",
                        "verificationStatus": "verified",
                    }
                )
        return {
            "kind": "solid_support",
            "face": "attached",
            "requiredSupport": "full",
            "verificationStatus": "verified",
            "whenRules": when_rules,
        }

    # 11. 壁掛け看板・はしご・トリップワイヤーフック・壁掛け旗
    if path in {"ladder", "tripwire_hook"} or path.endswith(("_wall_sign", "_wall_banner")):
        return {
            "kind": "solid_support",
            "face": "facing_opposite",
            "requiredSupport": "full",
            "verificationStatus": "verified",
        }

    # 12. 置き看板・置き旗・ケーキ・ろうそく
    if shape == "sign" or path.endswith("_banner") or path == "cake":
        return {
            "kind": "solid_support",
            "face": "down",
            "requiredSupport": "full",
            "verificationStatus": "verified",
        }
    if path == "candle" or path.endswith("_candle"):
        return {
            "kind": "solid_support",
            "face": "down",
            "requiredSupport": "center",
            "verificationStatus": "verified",
        }

    # 13. 吊り看板（壁掛け除く）
    if shape == "hanging_sign" and not path.endswith("_wall_hanging_sign"):
        return {
            "kind": "solid_support",
            "face": "up",
            "requiredSupport": "center",
            "verificationStatus": "verified",
        }

    # 14. アメジスト結晶・壁サンゴ扇
    if path in {
        "amethyst_cluster",
        "small_amethyst_bud",
        "medium_amethyst_bud",
        "large_amethyst_bud",
    }:
        return {
            "kind": "solid_support",
            "face": "facing_opposite",
            "requiredSupport": "full",
            "verificationStatus": "verified",
        }

    # 15. 水生・サンゴ・昆布（検証不能な水域環境条件 → unknown 明示）
    if path in {"kelp", "kelp_plant", "seagrass", "tall_seagrass", "lily_pad", "frogspawn"} or (
        ("coral" in path) and not path.endswith("_coral_block")
    ):
        return {
            "kind": "fluid_or_aquatic",
            "requiredSupport": "water_or_aquatic",
            "verificationStatus": "unknown",
            "unverifiedReasons": ["requires_water_or_aquatic_context"],
        }

    # 16. 検証不能な固有環境条件（光レベル・隣接水源等 → unknown として偽装しない）
    if path in {
        "brown_mushroom",
        "red_mushroom",
        "shelf_mushroom",
        "sugar_cane",
        "cactus",
        "cocoa",
        "nether_wart",
        "chorus_plant",
        "chorus_flower",
        "vine",
        "weeping_vines",
        "weeping_vines_plant",
        "twisting_vines",
        "twisting_vines_plant",
        "cave_vines",
        "cave_vines_plant",
        "glow_lichen",
        "sculk_vein",
        "pointed_dripstone",
        "sulfur_spike",
        "fire",
        "soul_fire",
        "bubble_column",
        "piston_head",
        "moving_piston",
        "pale_hanging_moss",
        "spore_blossom",
        "hanging_roots",
        "bamboo",
        "bamboo_sapling",
        "big_dripleaf",
        "big_dripleaf_stem",
        "small_dripleaf",
    }:
        return {
            "kind": "unknown",
            "requiredSupport": "unknown",
            "verificationStatus": "unknown",
            "unverifiedReasons": ["environment_dependent_can_survive"],
        }

    # 17. 土壌・基板依存の植物（葉・鉢植え・原木系を除く）
    if (
        (shape == "plant" or multi_cell is not None)
        and not path.endswith("_leaves")
        and not path.startswith("potted_")
        and path
        not in {
            "tripwire",
            "cobweb",
            "hay_block",
            "sponge",
            "wet_sponge",
            "slime_block",
            "honey_block",
            "honeycomb_block",
            "target",
            "dried_ghast",
            "sniffer_egg",
            "resin_block",
            "resin_clump",
        }
    ):
        reasons = ["substrate_tag_check_required"]
        if multi_cell is not None:
            reasons.append("multiblock_partner_required")
        return {
            "kind": "soil_plant",
            "face": "down",
            "requiredSupport": "soil_or_substrate",
            "verificationStatus": "partial",
            "unverifiedReasons": reasons,
        }

    # 18. 自立可能ブロック
    return {"kind": "none", "verificationStatus": "verified"}
