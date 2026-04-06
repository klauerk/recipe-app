from collections import OrderedDict


def group_items_by_category(items: list[dict], labels_by_id: dict[str, str]) -> OrderedDict:
    """Group shopping list items by label category.

    Args:
        items: list of shopping-list item dicts from Mealie
        labels_by_id: dict mapping label id -> label name

    Returns:
        OrderedDict of category name -> list of items.
        Categories sorted alphabetically with "Other" last.
    """
    if not items:
        return OrderedDict()

    groups: dict[str, list[dict]] = {}
    for item in items:
        label_id = item.get("labelId")
        category = labels_by_id.get(label_id, "Other") if label_id else "Other"
        groups.setdefault(category, []).append(item)

    # Sort: alphabetical categories, "Other" pinned last
    result = OrderedDict()
    for key in sorted(k for k in groups if k != "Other"):
        result[key] = sort_within_group(groups[key])
    if "Other" in groups:
        result["Other"] = sort_within_group(groups["Other"])
    return result


def sort_within_group(items: list[dict]) -> list[dict]:
    """Sort items within a group: unchecked first, then checked. Stable sort preserves relative order."""
    return sorted(items, key=lambda item: item.get("checked", False))
