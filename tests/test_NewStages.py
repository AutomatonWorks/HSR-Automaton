"""The workflow script that appends the stages a patch adds to StageDatabase.py."""

import importlib.util
from pathlib import Path

import pytest

from automaton_commons.gui import ConfigPayloadCore
from automaton_commons.utils.screen import ImageLoader
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / ".github" / "scripts" / "new_stages.py"
IMAGES = REPO / "hsr_automaton" / ".img"
DATABASE = REPO / "hsr_automaton" / "types" / "StageDatabase.py"


def Import(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def newStages():
    return Import(SCRIPT)


@pytest.fixture
def source():
    return DATABASE.read_text(encoding="utf-8")


def Stage(stageType, name):
    return {"type": stageType, "name": name, "text": f"Adds {name}."}


ONE_OF_EACH = [
    Stage("ornament_extraction", "Lanterns and Ledgers"),
    Stage("calyx_golden", "Bud of Aether: Lantern Quay"),
    Stage("calyx_crimson", 'Bud of The Hunt: "Gilded Shore" Lantern Quay'),
    Stage("stagnant_shadow", "Shape of Lanterns"),
    Stage("cavern_of_corrosion", "Path of Lanterns"),
    Stage("echo_of_war", "Feast of Lanterns"),
]


def Load(source, folder):
    """The database an edited source gives, imported from a file of its own."""
    path = folder / "EditedStageDatabase.py"
    path.write_text(source, encoding="utf-8")
    return Import(path).StageDatabase


def test_EditedDatabaseLoadsAndFindsEachStageByName(newStages, source, stageDB, tmp_path):
    updated, added = newStages.add_stages(source, ONE_OF_EACH)
    edited = Load(updated, tmp_path).GetInstance()
    names = {
        StageType.ORNAMENT_EXTRACTION: "Lanterns and Ledgers",
        StageType.CALYX_GOLD: "Bud of Aether (Lantern Quay)",
        StageType.CALYX_CRIMSON: 'Bud of The Hunt ("Gilded Shore" Lantern Quay)',
        StageType.STAGNANT_SHADOW: "Shape of Lanterns",
        StageType.CAVERN_OF_CORROSION: "Path of Lanterns",
        StageType.ECHO_OF_WAR: "Feast of Lanterns",
    }
    assert len(added) == len(names)
    for typeID, name in names.items():
        stage = edited.GetByNameAndType(name, typeID)
        assert stage.id == (stageDB.CountByTypeID(typeID) + 1)
        assert stage.image.endswith(f"-{stage.id:03d}")
    assert edited.GetOcrNameByID(StageType.CALYX_CRIMSON, edited.GetIdByName(names[StageType.CALYX_CRIMSON])) \
        == "Bud of The Hunt"
    assert edited.GetByName(names[StageType.CALYX_CRIMSON]).group == "The Hunt"


def test_SecondRunAddsNothing(newStages, source):
    updated, _ = newStages.add_stages(source, ONE_OF_EACH)
    assert newStages.add_stages(updated, ONE_OF_EACH) == (updated, [])


def test_StagesOfPastNotesAreAlreadyKnown(newStages, source):
    assert newStages.add_stages(source, [
        Stage("echo_of_war", "Borehole Planet's Past Nightmare"),
        Stage("ornament_extraction", "Bugs Incoming"),
        Stage("calyx_crimson", 'Bud of Elation: "World\'s End" Tavern'),
        Stage("calyx_crimson", "Bud of Destruction: Inkford Hermitage"),
    ]) == (source, [])


def test_SameLocationOnAnotherPathIsANewStage(newStages, source):
    _, added = newStages.add_stages(source, [Stage("calyx_crimson", "Bud of Elation: Inkford Hermitage")])
    assert len(added) == 1


def test_OtherTypesAreIgnored(newStages, source):
    assert newStages.add_stages(source, [Stage("simulated_universe", "World 10")]) == (source, [])


def test_EntriesAreWrittenLikeTheExistingOnes(newStages, source):
    for _, loader, _ in newStages.SECTIONS.values():
        for fields in newStages._section_entries(source, loader)[0]:
            assert newStages.entry_lines(fields) in source


def test_PrBodyListsMissingImagesAndGuesses(newStages, source, tmp_path):
    _, added = newStages.add_stages(source, ONE_OF_EACH)
    images = [fields["image"] for _, fields in added]
    (tmp_path / f"{images[0]}.png").write_bytes(b"")
    body = newStages.pr_body("4.8", added, tmp_path)
    assert f"`{images[0]}.png` present |" in body
    for image in images[1:]:
        assert f"`{image}.png` missing |" in body
    assert body.count(" (guessed) |") == 2
    assert "ocrName and shortName are guesses" in body
    assert "presets saved with the old ids" in body


def test_PrBodyLeavesOutTheRowOrderCheckWhenItDoesNotApply(newStages, source, tmp_path):
    _, added = newStages.add_stages(source, [Stage("echo_of_war", "Feast of Lanterns")])
    assert "presets saved with the old ids" not in newStages.pr_body("4.8", added, tmp_path)


def test_StageWithoutItsImageIsListedWithoutAPicture(newStages, source, stageDB, tmp_path, monkeypatch):
    updated, _ = newStages.add_stages(source, [Stage("echo_of_war", "Feast of Lanterns")])
    edited = Load(updated, tmp_path)
    monkeypatch.setattr(ConfigPayloadCore, "StageDatabase", edited)
    monkeypatch.setattr(ConfigPayloadCore, "StageTypeDatabase", StageTypeDatabase)
    monkeypatch.setattr(ConfigPayloadCore, "_icons", {})
    monkeypatch.setattr(ImageLoader, "IMAGE_DIR", str(IMAGES))
    # an image that no file will ever have, whatever the database grows to
    edited.GetInstance().GetByName("Feast of Lanterns").image = "Echo-999"
    rows = ConfigPayloadCore.StageTablesJson()["stages"][str(StageType.ECHO_OF_WAR)]
    assert [row["icon"] for row in rows if (row["name"] == "Feast of Lanterns")] == [""]
