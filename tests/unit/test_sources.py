"""Unit tests for the sources written to sources.md."""

from __future__ import annotations

from zen_creator import Model, SourceInformation

from zen_europe.elements.carriers.concrete_use import ConcreteUse


def test_concrete_demand_cites_only_the_datasets_read(model: Model) -> None:
    """ClinkerData holds nine datasets, the concrete demand reads four of them."""
    concrete_use = ConcreteUse(model=model)
    concrete_use._build_attribute("demand")

    (source,) = concrete_use.demand.sources
    assert isinstance(source, SourceInformation)
    assert isinstance(source.cited_metadata, dict)
    assert set(source.cited_metadata) == {
        "aidres",
        "british_geological_survey",
        "concrete_composition_ermco",
        "concrete_density_crista",
    }
