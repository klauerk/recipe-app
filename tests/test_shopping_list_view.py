import unittest
from views.shopping_list_view import group_items_by_category, sort_within_group


class TestGroupItemsByCategory(unittest.TestCase):

    def test_items_with_labels_grouped(self):
        items = [
            {"id": "1", "display": "tomatoes", "labelId": "lbl-produce", "checked": False},
            {"id": "2", "display": "milk", "labelId": "lbl-dairy", "checked": False},
            {"id": "3", "display": "lettuce", "labelId": "lbl-produce", "checked": False},
        ]
        labels_by_id = {
            "lbl-produce": "Produce",
            "lbl-dairy": "Dairy",
        }
        groups = group_items_by_category(items, labels_by_id)
        self.assertIn("Produce", groups)
        self.assertIn("Dairy", groups)
        self.assertEqual(len(groups["Produce"]), 2)
        self.assertEqual(len(groups["Dairy"]), 1)

    def test_items_without_label_go_to_other(self):
        items = [
            {"id": "1", "display": "mystery item", "labelId": None, "checked": False},
            {"id": "2", "display": "bulk spice", "labelId": "lbl-unknown", "checked": False},
        ]
        labels_by_id = {}  # No matching labels
        groups = group_items_by_category(items, labels_by_id)
        self.assertIn("Other", groups)
        self.assertEqual(len(groups["Other"]), 2)

    def test_other_is_last(self):
        items = [
            {"id": "1", "display": "tomatoes", "labelId": "lbl-produce", "checked": False},
            {"id": "2", "display": "stuff", "labelId": None, "checked": False},
            {"id": "3", "display": "milk", "labelId": "lbl-dairy", "checked": False},
        ]
        labels_by_id = {"lbl-produce": "Produce", "lbl-dairy": "Dairy"}
        groups = group_items_by_category(items, labels_by_id)
        keys = list(groups.keys())
        self.assertEqual(keys[-1], "Other")
        self.assertEqual(keys[:-1], sorted(keys[:-1]))

    def test_empty_items_returns_empty_dict(self):
        groups = group_items_by_category([], {})
        self.assertEqual(groups, {})

    def test_mixed_labeled_and_unlabeled(self):
        items = [
            {"id": "1", "display": "carrots", "labelId": "lbl-produce", "checked": False},
            {"id": "2", "display": "random thing", "labelId": None, "checked": False},
        ]
        labels_by_id = {"lbl-produce": "Produce"}
        groups = group_items_by_category(items, labels_by_id)
        self.assertEqual(len(groups["Produce"]), 1)
        self.assertEqual(len(groups["Other"]), 1)


class TestSortWithinGroup(unittest.TestCase):

    def test_unchecked_before_checked(self):
        items = [
            {"id": "1", "display": "milk", "checked": True},
            {"id": "2", "display": "bread", "checked": False},
            {"id": "3", "display": "eggs", "checked": False},
        ]
        sorted_items = sort_within_group(items)
        self.assertFalse(sorted_items[0]["checked"])
        self.assertFalse(sorted_items[1]["checked"])
        self.assertTrue(sorted_items[2]["checked"])

    def test_all_unchecked_preserves_order(self):
        items = [
            {"id": "1", "display": "a", "checked": False},
            {"id": "2", "display": "b", "checked": False},
        ]
        sorted_items = sort_within_group(items)
        self.assertEqual(sorted_items[0]["id"], "1")
        self.assertEqual(sorted_items[1]["id"], "2")

    def test_empty_list(self):
        self.assertEqual(sort_within_group([]), [])
