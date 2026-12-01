from pathlib import Path

from inventory import Inventory
from world_generation import generate_world
import save_handler
import character
from config_paths import asset_file, config_file

# World generation tests
def test_world_generation_is_reproducible():
    world_a, seed_a = generate_world(12345)
    world_b, seed_b = generate_world(12345)

    assert world_a == world_b
    assert seed_a == seed_b


def test_config_file_resolves_from_launch_directory(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    assert config_file("tile_type_assignment.json") == (
        tmp_path / "config" / "tile_type_assignment.json"
    )


def test_asset_file_resolves_from_launch_directory(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    assert asset_file("character1", "sprite.png") == (
        tmp_path / "assets" / "character1" / "sprite.png"
    )


def test_saves_are_rooted_in_user_documents():
    assert save_handler.SAVE_PATH == (
        Path.home() / "Documents" / "game" / "CircuitWorks" / "saves"
    )

# Inventory tests
def test_add_item_increases_quantity():
    inventory = Inventory()

    assert inventory.add_item("copper_wire", 5) is True
    assert inventory.get_quantity("copper_wire") == 5


def test_remove_item_decreases_quantity():
    inventory = Inventory()
    inventory.add_item("copper_wire", 5)

    assert inventory.remove_item("copper_wire", 2) is True
    assert inventory.get_quantity("copper_wire") == 3


def test_cannot_remove_more_items_than_owned():
    inventory = Inventory()
    inventory.add_item("copper_wire", 2)

    assert inventory.remove_item("copper_wire", 5) is False
    assert inventory.get_quantity("copper_wire") == 2


def test_invalid_item_is_rejected():
    inventory = Inventory()

    assert inventory.add_item("invalid_item", 1) is False


def test_inventory_data_can_be_restored():
    inventory = Inventory()
    inventory.add_item("copper_wire", 5)
    saved_data = inventory.to_dict()

    restored_inventory = Inventory()
    assert restored_inventory.load_dict(saved_data) is True
    assert restored_inventory.get_quantity("copper_wire") == 5


def test_stop_movement_clears_existing_acceleration():
    character.acceleration_x = 0.5
    character.acceleration_y = -0.25

    character.stop_movement()

    assert character.acceleration_x == 0
    assert character.acceleration_y == 0


def test_machine_coding_workspaces_round_trip_independently(tmp_path):
    machines = {
        (1, 2): {
            "machine_id": "miner",
            "orientation": 0,
            "orientation_name": "east",
            "coding_workspace": "mine iron",
        },
        (3, 4): {
            "machine_id": "assembler",
            "orientation": 1,
            "orientation_name": "south",
            "coding_workspace": "assemble wire",
        },
    }

    save_handler.save_entitys(tmp_path / "world", machines)

    loaded_machines = save_handler.load_entity(tmp_path / "world")

    assert loaded_machines[(1, 2)]["coding_workspace"] == "mine iron"
    assert loaded_machines[(3, 4)]["coding_workspace"] == "assemble wire"


def test_machine_without_saved_coding_workspace_remains_loadable(tmp_path):
    save_path = tmp_path / "world.entities"
    save_path.write_text(
        '[{"x": 1, "y": 2, "machine_id": "miner", "orientation": 0, '
        '"orientation_name": "east"}]',
        encoding="utf-8",
    )

    loaded_machines = save_handler.load_entity(tmp_path / "world")

    assert loaded_machines[(1, 2)]["machine_id"] == "miner"
    assert "coding_workspace" not in loaded_machines[(1, 2)]
  
