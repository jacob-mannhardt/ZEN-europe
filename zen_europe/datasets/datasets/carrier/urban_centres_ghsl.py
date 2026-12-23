"""Population and area of the urban centres of Europe (GHS-UCDB R2019A)."""

from __future__ import annotations

import io
import logging
import zipfile
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from zen_creator import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.settings.cache import get_active_cache_settings
from zen_europe.utils.utils import convert_ISO3_to_ISO2

# the urban centres are cached with the columns used and one row per urban centre
_CACHE_DIRECTORY = ("02-carrier", "transport", "ghsl")


class UrbanCentresGhsl(Dataset[pd.DataFrame]):
    """
    Dataset class for the urban centres of the GHS Urban Centre Database 2015
    (GHS-UCDB R2019A) of the Joint Research Centre.

    The database delimits 13,135 urban centres worldwide with at least 50,000
    inhabitants, from the Global Human Settlement Layer (GHSL). Each urban centre
    has its population in 2015 (P15) and its area (AREA, km2), from which its
    density follows. It is the density of the whole city that Mason et al. use to
    judge how far travel can shift from cars to other modes. An urban centre that
    crosses a border counts for the country with the largest share of it.
    """

    name = "urban_centres_ghsl"

    URL = (
        "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/"
        "GHS_STAT_UCDB2015MT_GLOBE_R2019A/V1-2/"
        "GHS_STAT_UCDB2015MT_GLOBE_R2019A_V1_2.zip"
    )
    CSV_SUFFIX = "R2019A_V1_2.csv"
    CACHE_FILE = "ghsl_urban_centres.feather"
    TIMEOUT = 600

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "GHS Urban Centre Database 2015, multitemporal and multidimensional "
                "attributes, R2019A"
            ),
            author=[
                "A. J. Florczyk",
                "C. Corbane",
                "M. Schiavina",
                "M. Pesaresi",
                "L. Maffenini",
                "M. Melchiorri",
                "P. Politis",
                "F. Sabo",
                "S. Freire",
                "D. Ehrlich",
                "T. Kemper",
                "P. Tommasi",
                "D. Airaghi",
                "L. Zanchetta",
            ],
            publication="European Commission, Joint Research Centre (JRC)",
            publication_year=2019,
            url="https://doi.org/10.2905/53473144-B88C-44BC-B4A3-4583ED1F547E",
        )

    def _set_path(self) -> Path | None:
        if self.source_path is None:
            return None
        path = Path(self.source_path).joinpath(*_CACHE_DIRECTORY)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _set_data(self) -> pd.DataFrame:
        """The population (2015) and area (km2) of each urban centre and its node."""
        cache_path = None if self.path is None else self.path / self.CACHE_FILE
        overwrite = get_active_cache_settings().overwrite_ghsl_urban_centres
        if cache_path is not None and cache_path.exists() and not overwrite:
            return pd.read_feather(cache_path)
        data = self._download()
        if cache_path is not None:
            data.to_feather(cache_path)
        return data

    def _download(self) -> pd.DataFrame:
        """Download the database and keep the urban centres of the model nodes."""
        logging.info("Downloading the GHS Urban Centre Database from the JRC ...")
        response = requests.get(self.URL, timeout=self.TIMEOUT)
        response.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            member = next(
                name for name in archive.namelist() if name.endswith(self.CSV_SUFFIX)
            )
            with archive.open(member) as file:
                raw = pd.read_csv(
                    file,
                    usecols=["CTR_MN_ISO", "P15", "AREA"],
                    encoding="latin-1",
                    low_memory=False,
                )
        raw["node"] = convert_ISO3_to_ISO2(raw["CTR_MN_ISO"])
        data = raw.dropna(subset=["node"]).rename(
            columns={"P15": "population", "AREA": "area"}
        )
        return data[["node", "population", "area"]].reset_index(drop=True)

    # -------- methods ------------------------

    def get_population_shares(
        self, nodes: Sequence[str], lower_bounds: Sequence[float]
    ) -> pd.DataFrame:
        """
        Get the share of the urban population of each node that lives in each
        density category.

        The density of an urban centre is its population divided by its area. A
        category starts at its lower bound (people/km2) and ends at the next one.
        Urban centres below the first bound count in the total of the node, but not
        in a category, so that the shares of a node sum to less than 1 there.

        Args:
            nodes: The nodes (ISO2 country codes, EL for Greece, UK).
            lower_bounds: The lower bounds of the categories, ascending.

        Returns:
            pd.DataFrame: The shares per node (rows) and category (columns, named
                by their lower bound). Nodes without urban centres have 0.
        """
        density = self.data["population"] / self.data["area"]
        edges = [0, *lower_bounds, np.inf]
        category = pd.cut(density, edges, right=False, labels=[0, *lower_bounds])
        population = self.data["population"].groupby(
            [self.data["node"], category], observed=False
        )
        by_category = population.sum().unstack()
        by_category.columns = pd.Index(by_category.columns.to_list(), name="density")
        shares = by_category.div(by_category.sum(axis=1), axis=0)
        # the first column, 0, holds the urban centres below the first bound
        return shares.reindex(list(nodes)).fillna(0.0).drop(columns=0)
