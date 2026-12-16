"""Turn a SpeciesNet label into a watch-list name.

A label is "uuid;class;order;family;genus;species;common name"; ranks the model
could not decide are empty.
"""

UNIDENTIFIED = "unidentified animal"

# Families with pets or livestock and no watch-list animal.
IGNORED_FAMILIES = {"canidae", "bovidae", "equidae", "camelidae"}


def watch_name(label: str, watch_list: list[str]) -> str | None:
    """Return the name to alert on, or None if this label should be ignored."""
    _, class_, order, family, genus, species, common = label.split(";")

    if common in ("human", "vehicle", "blank") or common.startswith("domestic "):
        return None
    if class_ not in ("", "mammalia") or genus == "homo" or family == "hominidae":
        return None

    name = _taxonomy_name(order, family, genus, species)
    if name:
        return name if name in watch_list else None
    if species or family in IGNORED_FAMILIES:
        return None
    return UNIDENTIFIED


def _taxonomy_name(order: str, family: str, genus: str, species: str) -> str | None:
    if family == "elephantidae":
        return "elephant"
    if (genus, species) == ("sus", "scrofa"):
        return "wild boar"
    if order == "primates":
        return "monkey"
    if family == "cervidae":
        return "deer"
    if family == "ursidae":
        return "bear"
    if genus == "panthera" and species in ("pardus", "tigris"):
        return "leopard" if species == "pardus" else "tiger"
    return None
