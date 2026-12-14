from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator import Element
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData
from zen_creator.utils.settings import Settings

# demandreductioncircularity: sheets with the passenger-km of public transport
PUBLIC_TRANSPORT_SHEETS = ["bus_mileage", "tram_mileage", "train_mileage"]


class StatisticalPocketbookTransport(Dataset[dict[str, pd.Series]]):
    """
    Statistical pocketbook transport dataset class.

    This class implements the specific behavior for the
    Statistical Pocketbook Transport dataset.
    """

    name = "statistical_pocketbook_transport"

    def __init__(self, settings: Settings, source_path: Path | str | None = None):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=("EU transport in figures: Statistical pocketbook 2022"),
            author=[
                "Directorate-General for Mobility and Transport "
                "(European Commission)"
            ],
            publication="Publication Office of the European Union",
            publication_year=2022,
            url="https://op.europa.eu/en/publication-detail/-/publication/f656ef8e-3e0e-11ed-92ed-01aa75ed71a1/language-en",
        )

    def _set_path(self) -> Path | None:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset.")
        return Path(self.source_path) / "02-carrier" / "transport" / "mileage_EU.xlsx"

    def _set_data(self) -> dict[str, pd.Series]:
        types = ["passenger_mileage", "truck_mileage"]
        time_series_year = self.settings.time.time_series_year
        data: dict[str, pd.Series] = {}
        for t in types:
            sheet = pd.read_excel(self.path, sheet_name=t).set_index("Column1")
            data[t] = sheet[str(time_series_year)].str.replace(" ", "").astype(float)
        # demandreductioncircularity: passenger-km of buses and coaches, trams and
        # metros and railways (sheets added in the MSc thesis of U. Bhagole);
        # '-' (not reported) is read as missing
        for t in PUBLIC_TRANSPORT_SHEETS:
            sheet = pd.read_excel(self.path, sheet_name=t).set_index("Column1")
            data[t] = pd.to_numeric(
                sheet[str(time_series_year)].astype(str).str.replace(" ", ""),
                errors="coerce",
            )
        # some year columns of the raw file hold changes in % instead of pkm (the
        # 2020 column of bus_mileage), which shows as negative values
        for t, values in data.items():
            if (values.dropna() < 0).any():
                raise AssertionError(
                    f"Sheet '{t}' of {self.path} has negative values in column "
                    f"'{time_series_year}'; check that it holds pkm and not changes "
                    "in %."
                )
        return data

    # -------- methods ------------------------
    def get_total_mileage(self, element: Element) -> pd.Series:
        """
        Get the total mileage.

        Returns:
            A pandas Series containing the total mileage.
        """
        data = self.data[element.name]
        data = data.loc[element.model.config.system.set_nodes] * 1000  # million km/a
        data.index.name = "node"
        data.name = "demand"
        return data

    # demandreductioncircularity: passenger-km per transport mode
    def get_mode_mileage(self, mode: str, nodes: list[str]) -> pd.Series:
        """
        Get the annual passenger-km of one transport mode.

        Args:
            mode: 'passenger_mileage' (cars), 'bus_mileage', 'tram_mileage' or
                'train_mileage'.
            nodes: The nodes to return.

        Returns:
            pd.Series: Million passenger-km per year and node, NaN where the
                pocketbook reports no value.
        """
        data = self.data[mode].reindex(nodes) * 1000  # million pkm/a
        data.index.name = "node"
        data.name = mode
        return data
