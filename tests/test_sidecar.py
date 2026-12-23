"""blockdata v2 サイドカー抽出器・スキーマ・CLI の単体テスト。"""

from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from mcblockdata.cli import main as cli_main
from mcblockdata.sidecar import (
    SIDECAR_SCHEMA_PATH,
    SUPPORTED_VERSIONS,
    build_sidecar,
    build_sidecar_from_file,
    sha256_file,
    validate_sidecar,
)


def _block(
    *,
    shape: str = "full",
    material: str = "stone",
    properties: dict[str, list[str]] | None = None,
    default: dict[str, str] | None = None,
    render: str = "model",
) -> dict:
    return {
        "properties": properties or {},
        "default": default or {},
        "material": material,
        "shape": shape,
        "tint": "none",
        "light": [{"when": {}, "emission": 0, "opacity": 15}],
        "render": render,
    }


@pytest.fixture
def sample_v1_blockdata() -> dict:
    return {
        "formatVersion": 1,
        "minecraftVersion": "26.3",
        "dataVersion": 5023,
        "generator": {
            "repository": "mc-blueprint/mc-blueprint-blockdata",
            "version": "1.0.0",
            "commit": "deadbeef",
        },
        "blocks": {
            "minecraft:oak_fence": _block(
                shape="fence",
                material="wood",
                properties={
                    "north": ["true", "false"],
                    "south": ["true", "false"],
                    "east": ["true", "false"],
                    "west": ["true", "false"],
                    "waterlogged": ["true", "false"],
                },
            ),
            "minecraft:cobblestone_wall": _block(
                shape="wall",
                material="stone",
                properties={
                    "up": ["true", "false"],
                    "north": ["none", "low", "tall"],
                    "waterlogged": ["true", "false"],
                },
            ),
            "minecraft:oak_stairs": _block(
                shape="stairs",
                material="wood",
                properties={
                    "facing": ["north", "south", "east", "west"],
                    "half": ["top", "bottom"],
                    "shape": [
                        "straight",
                        "inner_left",
                        "inner_right",
                        "outer_left",
                        "outer_right",
                    ],
                    "waterlogged": ["true", "false"],
                },
            ),
            "minecraft:red_carpet": _block(shape="carpet", material="wool"),
            "minecraft:tripwire": _block(shape="plant", material="plant"),
            "minecraft:soul_sand": _block(shape="full", material="sand"),
            "minecraft:oak_leaves": _block(
                shape="plant",
                material="plant",
                properties={
                    "distance": ["1", "2", "3", "4", "5", "6", "7"],
                    "persistent": ["true", "false"],
                    "waterlogged": ["true", "false"],
                },
            ),
            "minecraft:oak_door": _block(
                shape="door",
                material="wood",
                properties={
                    "facing": ["north", "south", "east", "west"],
                    "half": ["lower", "upper"],
                    "hinge": ["left", "right"],
                    "open": ["true", "false"],
                    "powered": ["true", "false"],
                },
            ),
            "minecraft:purpur_pillar": _block(
                shape="full",
                material="stone",
                properties={"axis": ["x", "y", "z"]},
            ),
            "minecraft:end_stone": _block(shape="full", material="stone"),
            "minecraft:netherrack": _block(shape="full", material="stone"),
            "minecraft:oak_trapdoor": _block(
                shape="trapdoor",
                material="wood",
                properties={
                    "facing": ["north", "south", "east", "west"],
                    "half": ["top", "bottom"],
                    "open": ["true", "false"],
                    "powered": ["true", "false"],
                    "waterlogged": ["true", "false"],
                },
            ),
            "minecraft:daylight_detector": _block(
                shape="full",
                material="light",
                properties={"inverted": ["true", "false"], "power": ["0", "15"]},
            ),
            "minecraft:hopper": _block(
                shape="full",
                material="metal",
                properties={"facing": ["down", "north", "south", "east", "west"]},
            ),
            "minecraft:sand": _block(shape="full", material="sand"),
            "minecraft:brown_mushroom": _block(shape="plant", material="plant"),
            "minecraft:vine": _block(shape="plant", material="plant"),
            "minecraft:lantern": _block(
                shape="full",
                material="light",
                properties={"hanging": ["true", "false"], "waterlogged": ["true", "false"]},
            ),
        },
        "families": {},
        "tints": {"grass": {}, "foliage": {}, "water": {}},
    }


def _match_profile(entry: dict, state: dict[str, str]) -> dict:
    for profile in entry["supportProfiles"]:
        if all(state.get(k) == v for k, v in profile["when"].items()):
            return profile["faces"]
    raise AssertionError(f"状態 {state} に一致する supportProfile がありません")


def test_sidecar_schema_is_valid_draft_2020_12():
    schema = json.loads(SIDECAR_SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)


def test_representative_blocks_support_survival_physics_and_context(sample_v1_blockdata):
    dummy_sha = "a" * 64
    sidecar = build_sidecar(sample_v1_blockdata, base_sha256=dummy_sha, commit="abc1234")
    validate_sidecar(sidecar, base_data=sample_v1_blockdata, base_sha256=dummy_sha)
    bs = sidecar["blocks"]

    # 柵: center のみ true（full/rigid は false）、AUTO_CONNECT、TIMBER
    fence = bs["minecraft:oak_fence"]
    fence_faces = _match_profile(fence, {})
    assert fence_faces["up"] == {
        "full": False,
        "center": True,
        "rigid": False,
        "carpetSupport": True,
    }
    assert fence_faces["north"]["full"] is False
    assert "AUTO_CONNECT" in fence["physicsFlags"]["flags"]
    assert "TIMBER" in fence["contextTags"]

    # 塀: up=true で center=true、up=false で center=false
    wall = bs["minecraft:cobblestone_wall"]
    assert _match_profile(wall, {"up": "true"})["up"]["center"] is True
    assert _match_profile(wall, {"up": "false"})["up"]["center"] is False
    assert "PROCESSED_STONE" in wall["contextTags"]

    # 階段: 6面別支持（half / facing / shape）
    stairs = bs["minecraft:oak_stairs"]
    bottom_n = _match_profile(
        stairs, {"half": "bottom", "facing": "north", "shape": "straight"}
    )
    assert bottom_n["down"]["full"] is True
    assert bottom_n["up"]["full"] is False
    assert bottom_n["north"]["full"] is True
    assert bottom_n["south"]["full"] is False
    assert bottom_n["east"]["full"] is False
    assert bottom_n["west"]["full"] is False

    top_n = _match_profile(stairs, {"half": "top", "facing": "north", "shape": "straight"})
    assert top_n["up"]["full"] is True
    assert top_n["down"]["full"] is False
    assert top_n["north"]["full"] is True

    inner_l = _match_profile(
        stairs, {"half": "bottom", "facing": "north", "shape": "inner_left"}
    )
    assert inner_l["north"]["full"] is True
    assert inner_l["west"]["full"] is True
    assert inner_l["east"]["full"] is False

    outer_l = _match_profile(
        stairs, {"half": "bottom", "facing": "north", "shape": "outer_left"}
    )
    assert all(outer_l[d]["full"] is False for d in ("north", "south", "east", "west"))

    # カーペットと糸
    carpet = bs["minecraft:red_carpet"]
    assert _match_profile(carpet, {})["up"] == {
        "full": False,
        "center": False,
        "rigid": False,
        "carpetSupport": False,
    }
    assert carpet["survivalRule"]["kind"] == "carpet_like"
    assert carpet["survivalRule"]["requiredSupport"] == "non_air_or_carpet_support"

    tripwire = bs["minecraft:tripwire"]
    assert _match_profile(tripwire, {})["up"] == {
        "full": False,
        "center": False,
        "rigid": False,
        "carpetSupport": True,
    }

    # ソウルサンド: フル支持 + NETHER 分離
    soul_sand = bs["minecraft:soul_sand"]
    assert _match_profile(soul_sand, {})["up"]["full"] is True
    assert soul_sand["contextTags"] == ["NETHER"]

    # 葉: 支持面全 false（carpetSupport のみ true）+ NEEDS_PERSISTENT
    leaves = bs["minecraft:oak_leaves"]
    assert _match_profile(leaves, {})["up"] == {
        "full": False,
        "center": False,
        "rigid": False,
        "carpetSupport": True,
    }
    assert "NEEDS_PERSISTENT" in leaves["physicsFlags"]["flags"]
    assert "WATERLOGGABLE" in leaves["physicsFlags"]["flags"]
    assert leaves["contextTags"] == ["OVERWORLD_NATURAL"]

    # ドア: multiCell + MULTIBLOCK + half 別 survivalRule
    door = bs["minecraft:oak_door"]
    assert "MULTIBLOCK" in door["physicsFlags"]["flags"]
    assert door["multiCell"] == {
        "kind": "door",
        "partProperty": "half",
        "baseValue": "lower",
        "partnerValue": "upper",
        "offset": [0, 1, 0],
        "offsetFromFacing": False,
    }
    assert len(door["survivalRule"]["whenRules"]) == 2

    # プルパー・エンドストーン・ネザーラック: 通常石材から分離
    for block_id in ("minecraft:purpur_pillar", "minecraft:end_stone"):
        tags = bs[block_id]["contextTags"]
        assert "END_FANTASY" in tags
        assert "PROCESSED_STONE" not in tags
        assert "BUILDING_STANDARD" not in tags
    nether_tags = bs["minecraft:netherrack"]["contextTags"]
    assert "NETHER" in nether_tags
    assert "PROCESSED_STONE" not in nether_tags
    assert "BUILDING_STANDARD" not in nether_tags

    # トラップドア: open/half/facing 別の 6 面支持
    trapdoor = bs["minecraft:oak_trapdoor"]
    td_top = _match_profile(trapdoor, {"open": "false", "half": "top"})
    assert td_top["up"]["full"] is True
    assert td_top["down"]["full"] is False
    td_bottom = _match_profile(trapdoor, {"open": "false", "half": "bottom"})
    assert td_bottom["down"]["full"] is True
    assert td_bottom["up"]["full"] is False
    td_open_n = _match_profile(trapdoor, {"open": "true", "facing": "north"})
    assert td_open_n["south"]["full"] is True
    assert td_open_n["north"]["full"] is False
    assert td_open_n["up"]["full"] is False

    # 日照センサー: down=full, up=false
    detector = bs["minecraft:daylight_detector"]
    det_faces = _match_profile(detector, {})
    assert det_faces["down"]["full"] is True
    assert det_faces["up"]["full"] is False
    assert det_faces["up"]["center"] is False
    assert det_faces["up"]["rigid"] is False
    assert "REDSTONE_UTILITY" in detector["contextTags"]

    # ホッパー: rigid のみ true（full/center は false — 独立フラグの実証）
    hopper = bs["minecraft:hopper"]
    assert _match_profile(hopper, {})["up"] == {
        "full": False,
        "center": False,
        "rigid": True,
        "carpetSupport": True,
    }

    # 砂: GRAVITY
    sand = bs["minecraft:sand"]
    assert "GRAVITY" in sand["physicsFlags"]["flags"]
    assert sand["survivalRule"]["kind"] == "gravity"

    # 検証不能な環境条件は unknown 明示（成立偽装しない）
    for block_id in ("minecraft:brown_mushroom", "minecraft:vine"):
        rule = bs[block_id]["survivalRule"]
        assert rule["kind"] == "unknown"
        assert rule["verificationStatus"] == "unknown"
        assert rule["unverifiedReasons"]

    # ランタン: hanging=true/false で up/down の center 支持
    lantern = bs["minecraft:lantern"]
    assert {r["when"]["hanging"]: r["face"] for r in lantern["survivalRule"]["whenRules"]} == {
        "true": "up",
        "false": "down",
    }


@pytest.mark.parametrize(
    "mutation",
    [
        "sha_mismatch",
        "missing_block",
        "bad_when_value",
        "no_fallback_profile",
        "fake_verified_unknown",
        "flags_mismatch",
    ],
)
def test_validate_sidecar_rejects_inconsistencies(sample_v1_blockdata, mutation):
    dummy_sha = "b" * 64
    sidecar = build_sidecar(sample_v1_blockdata, base_sha256=dummy_sha, commit="abc1234")
    broken = copy.deepcopy(sidecar)

    if mutation == "sha_mismatch":
        broken["baseBlockdataSha256"] = "c" * 64
    elif mutation == "missing_block":
        del broken["blocks"]["minecraft:sand"]
    elif mutation == "bad_when_value":
        broken["blocks"]["minecraft:oak_stairs"]["supportProfiles"][0]["when"]["half"] = "middle"
    elif mutation == "no_fallback_profile":
        broken["blocks"]["minecraft:oak_fence"]["supportProfiles"][0]["when"] = {"north": "true"}
    elif mutation == "fake_verified_unknown":
        broken["blocks"]["minecraft:vine"]["survivalRule"]["verificationStatus"] = "verified"
    elif mutation == "flags_mismatch":
        broken["blocks"]["minecraft:sand"]["physicsFlags"]["flags"] = []

    with pytest.raises(ValueError):
        validate_sidecar(broken, base_data=sample_v1_blockdata, base_sha256=dummy_sha)


def test_sidecar_file_generation_and_cli(tmp_path, sample_v1_blockdata):
    v1_path = tmp_path / "blockdata-26.3.json"
    raw = json.dumps(sample_v1_blockdata, indent=2) + "\n"
    v1_path.write_text(raw, encoding="utf-8", newline="\n")
    expected_sha = hashlib.sha256(v1_path.read_bytes()).hexdigest()

    out_dir = tmp_path / "out"
    sidecar, out_path = build_sidecar_from_file(v1_path, output_dir=out_dir, commit="abc1234")
    assert out_path == out_dir / "blockdata-v2-sidecar-26.3.json"
    assert sidecar["baseBlockdataSha256"] == expected_sha
    assert b"\r" not in out_path.read_bytes()

    cli_out = tmp_path / "cli_out"
    exit_code = cli_main(
        ["sidecar", "--blockdata", str(v1_path), "--output-dir", str(cli_out)]
    )
    assert exit_code == 0
    cli_file = cli_out / "blockdata-v2-sidecar-26.3.json"
    assert cli_file.is_file()
    loaded = json.loads(cli_file.read_text(encoding="utf-8"))
    validate_sidecar(loaded, base_data=sample_v1_blockdata, base_sha256=expected_sha)


def test_generated_four_versions_if_present():
    """dist/ と MCBLOCKDATA_V1_DIR がある場合、全4版サイドカーのスキーマとSHA-256整合を検証する。"""
    repo_root = Path(__file__).resolve().parents[1]
    dist_dir = repo_root / "dist"
    v1_dir_env = os.environ.get("MCBLOCKDATA_V1_DIR")
    if not (dist_dir.is_dir() and v1_dir_env):
        pytest.skip("MCBLOCKDATA_V1_DIR 未指定または dist/ 未生成")
    v1_dir = Path(v1_dir_env)
    for version in SUPPORTED_VERSIONS:
        sidecar_path = dist_dir / f"blockdata-v2-sidecar-{version}.json"
        v1_path = v1_dir / f"blockdata-{version}.json"
        assert sidecar_path.is_file(), f"未生成: {sidecar_path}"
        assert v1_path.is_file(), f"参照元なし: {v1_path}"
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        base_data = json.loads(v1_path.read_text(encoding="utf-8"))
        validate_sidecar(sidecar, base_data=base_data, base_sha256=sha256_file(v1_path))
        assert b"\r" not in sidecar_path.read_bytes()
