"""Unit tests for the source tree page of the docs, docs/source_tree_docs.py."""

import ast
import sys
import textwrap
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "docs"))
from source_tree_docs import FactVisitor, SourceTree, node_id  # noqa: E402

from zen_europe.datasets.dataset_collections.car_occupancy import (  # noqa: E402
    CarOccupancy,
)
from zen_europe.datasets.datasets.technology.car_mileage_kba import (  # noqa: E402
    CarMileageKBA,
)


def facts(source: str, **namespace):
    """The facts of the function in source, with the names of namespace."""
    visitor = FactVisitor({"cast": __import__("typing").cast, **namespace})
    visitor.visit(ast.parse(textwrap.dedent(source)).body[0])
    return visitor.facts


@pytest.fixture(scope="module")
def tree() -> dict:
    return SourceTree().to_dict()


def uses_of(tree: dict, element: str, attribute: str) -> dict[str, dict]:
    uses = tree["elements"][element]["attributes"][attribute]["uses"]
    return {use["id"].rsplit(".", 1)[1]: use for use in uses}


# ---------- reading a function ----------


def test_use_with_method_and_condition_after_early_return():
    result = facts(
        """
        def _set_x(self):
            if not self.settings.flag:
                return self.x
            dataset = CarMileageKBA(self.source_path)
            return dataset.get_vehicle_km(2019)
        """,
        CarMileageKBA=CarMileageKBA,
    )
    use = result.uses[node_id(CarMileageKBA)]
    assert use["methods"] == {"get_vehicle_km"}
    assert use["conditions"] == {"self.settings.flag"}


def test_use_in_else_branch_is_negated():
    result = facts(
        """
        def _set_x(self):
            if self.settings.flag:
                return self.x
            else:
                return CarOccupancy(self.settings, self.source_path).convert_to_pkm(1)
        """,
        CarOccupancy=CarOccupancy,
    )
    assert result.uses[node_id(CarOccupancy)]["conditions"] == {
        "not self.settings.flag"
    }


def test_negated_comparison_is_inverted():
    result = facts(
        """
        def get_x(self, name):
            if name == "wind":
                return 0
            return CarMileageKBA(self.source_path).get_vehicle_km(2019)
        """,
        CarMileageKBA=CarMileageKBA,
    )
    assert result.uses[node_id(CarMileageKBA)]["conditions"] == {"name != 'wind'"}


def test_data_keys_read_by_subscript_cast_and_mark_used():
    result = facts(
        """
        def get_x(self):
            kba = cast(CarMileageKBA, self.data["kba"])
            self.mark_used("pocketbook")
            return kba.get_vehicle_km(2019) + self.data.get("other").value
        """,
        CarMileageKBA=CarMileageKBA,
    )
    assert set(result.keys) == {"kba", "pocketbook", "other"}
    assert result.keys["kba"]["methods"] == {"get_vehicle_km"}
    # a key read through cast is a read, not a dataset instantiated in the method
    assert result.uses == {}
    assert not result.dynamic_keys


def test_key_computed_at_run_time_is_dynamic():
    result = facts("""
        def get_x(self, name):
            return self.data[name]
        """)
    assert result.dynamic_keys


# ---------- the tree of the package ----------


def test_every_id_is_described(tree):
    nodes = tree["nodes"]
    for element in tree["elements"].values():
        for attribute in element["attributes"].values():
            assert all(use["id"] in nodes for use in attribute["uses"])
    for node in nodes.values():
        assert all(use["id"] in nodes for use in node.get("uses", []))
        assert all(target in nodes for target in node.get("inputs", {}).values())


def test_every_collection_has_inputs_and_every_dataset_metadata(tree):
    for target, node in tree["nodes"].items():
        if node["kind"] == "collection":
            assert node["inputs"], target
        if node["kind"] == "dataset":
            assert node["metadata"] is not None, target


def test_bev_attributes_reach_their_collections(tree):
    uses = uses_of(tree, "BEV", "conversion_factor")
    assert uses["CarOccupancy"]["methods"] == ["convert_to_pkm"]
    assert uses["PassengerCarsCox"]["methods"] == ["get_conversion_factor"]
    existing = uses_of(tree, "BEV", "capacity_existing")["ExistingVehicleCapacity"]
    assert existing["conditions"] == [
        "self.settings.investment.use_existing_capacities"
    ]


def test_collection_method_reads_its_keys(tree):
    collection = tree["nodes"][node_id(CarOccupancy)]
    keys = collection["methods"]["convert_to_pkm"]["keys"]
    assert set(keys) == set(collection["inputs"])
    assert keys["car_mileage_kba"]["methods"] == ["get_vehicle_km"]


def test_dataset_raw_path(tree):
    bfe = next(n for n in tree["nodes"].values() if n["class"] == "BFE")
    assert bfe["raw"][0]["path"] == "02-carrier/heat/12361-VWZ_Webtabellen_2024.xlsx"
