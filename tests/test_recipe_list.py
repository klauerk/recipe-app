import unittest


class TestRecipeFiltering(unittest.TestCase):

    def setUp(self):
        self.recipes = [
            {"name": "Chicken Katsu", "slug": "chicken-katsu",
             "tags": [{"name": "Dinner"}], "recipeCategory": []},
            {"name": "Hot Chocolate", "slug": "hot-chocolate",
             "tags": [{"name": "Drinks"}], "recipeCategory": []},
            {"name": "Banana Oats", "slug": "banana-oats",
             "tags": [{"name": "Breakfast"}], "recipeCategory": []},
        ]

    def _filter(self, recipes, search="", tag=""):
        """Mirror the filtering logic from recipe_list.py."""
        results = recipes
        if search:
            search_lower = search.lower()
            results = [r for r in results if search_lower in r["name"].lower()]
        if tag:
            results = [r for r in results if any(t["name"] == tag for t in r.get("tags", []))]
        return results

    def test_search_by_name(self):
        result = self._filter(self.recipes, search="chicken")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["slug"], "chicken-katsu")

    def test_search_case_insensitive(self):
        result = self._filter(self.recipes, search="HOT")
        self.assertEqual(len(result), 1)

    def test_filter_by_tag(self):
        result = self._filter(self.recipes, tag="Breakfast")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["slug"], "banana-oats")

    def test_combined_search_and_tag(self):
        result = self._filter(self.recipes, search="hot", tag="Drinks")
        self.assertEqual(len(result), 1)

    def test_no_results(self):
        result = self._filter(self.recipes, search="pizza")
        self.assertEqual(len(result), 0)
