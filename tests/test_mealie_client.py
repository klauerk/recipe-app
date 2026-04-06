import unittest
from unittest.mock import patch, MagicMock
from api.mealie_client import MealieClient


class TestMealieClient(unittest.TestCase):

    def test_check_connection_success(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {"email": "user@test.com"}
            MockSession.return_value.get.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            result = client.check_connection()
            self.assertTrue(result)

    def test_check_connection_failure(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            MockSession.return_value.get.side_effect = Exception("Connection refused")
            client = MealieClient("http://localhost:3000", "fake-token")
            result = client.check_connection()
            self.assertFalse(result)

    def test_get_all_recipes_paginates(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            page1 = MagicMock()
            page1.status_code = 200
            page1.json.return_value = {
                "page": 1, "total_pages": 2,
                "items": [{"slug": "recipe-1", "name": "Recipe 1"}],
            }
            page2 = MagicMock()
            page2.status_code = 200
            page2.json.return_value = {
                "page": 2, "total_pages": 2,
                "items": [{"slug": "recipe-2", "name": "Recipe 2"}],
            }
            MockSession.return_value.get.side_effect = [page1, page2]
            client = MealieClient("http://localhost:3000", "fake-token")
            recipes = client.get_all_recipes()
            self.assertEqual(len(recipes), 2)
            self.assertEqual(recipes[0]["slug"], "recipe-1")
            self.assertEqual(recipes[1]["slug"], "recipe-2")

    def test_get_recipe_by_slug(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "slug": "hot-chocolate", "name": "Hot Chocolate",
                "recipeIngredient": [{"note": "3 cups milk"}],
                "recipeInstructions": [{"text": "Heat milk"}],
            }
            MockSession.return_value.get.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            recipe = client.get_recipe("hot-chocolate")
            self.assertEqual(recipe["name"], "Hot Chocolate")

    def test_create_recipe(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 201
            mock_resp.json.return_value = "new-recipe"
            MockSession.return_value.post.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            slug = client.create_recipe("New Recipe")
            self.assertEqual(slug, "new-recipe")

    def test_update_recipe(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            # Mock the GET response (from get_recipe called inside update_recipe)
            get_resp = MagicMock()
            get_resp.status_code = 200
            get_resp.json.return_value = {"slug": "hot-chocolate", "name": "Hot Chocolate"}
            # Mock the PUT response
            put_resp = MagicMock()
            put_resp.status_code = 200
            MockSession.return_value.get.return_value = get_resp
            MockSession.return_value.put.return_value = put_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            client.update_recipe("hot-chocolate", {"name": "Hot Cocoa"})
            MockSession.return_value.put.assert_called_once()

    def test_delete_recipe(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            MockSession.return_value.delete.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            client.delete_recipe("hot-chocolate")
            MockSession.return_value.delete.assert_called_once()

    def test_import_from_url(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 201
            mock_resp.json.return_value = "imported-recipe"
            MockSession.return_value.post.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            slug = client.import_from_url("https://example.com/recipe")
            self.assertEqual(slug, "imported-recipe")

    def test_get_mealplan_week(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "page": 1, "total_pages": 1,
                "items": [
                    {"id": 1, "date": "2026-04-06", "entryType": "dinner",
                     "title": "", "text": "", "recipeId": "abc-123",
                     "recipe": {"name": "Pasta", "slug": "pasta"}},
                ],
            }
            MockSession.return_value.get.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            entries = client.get_mealplan("2026-04-06", "2026-04-12")
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["entryType"], "dinner")
            MockSession.return_value.get.assert_called_once()
            call_kwargs = MockSession.return_value.get.call_args
            self.assertIn("start_date", call_kwargs.kwargs.get("params", call_kwargs[1].get("params", {})))

    def test_create_mealplan_entry(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 201
            mock_resp.json.return_value = {
                "id": 5, "date": "2026-04-07", "entryType": "dinner",
                "recipeId": "abc-123", "recipe": {"name": "Pasta", "slug": "pasta"},
            }
            MockSession.return_value.post.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            entry = client.create_mealplan_entry("2026-04-07", "dinner", recipe_id="abc-123")
            self.assertEqual(entry["id"], 5)
            self.assertEqual(entry["entryType"], "dinner")

    def test_delete_mealplan_entry(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            MockSession.return_value.delete.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            client.delete_mealplan_entry(5)
            MockSession.return_value.delete.assert_called_once()

    def test_get_shopping_lists(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "page": 1, "per_page": 50, "total": 2, "total_pages": 1,
                "items": [
                    {"id": "list-1", "name": "Weekly Groceries"},
                    {"id": "list-2", "name": "Costco Run"},
                ],
            }
            MockSession.return_value.get.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            lists = client.get_shopping_lists()
            self.assertEqual(len(lists), 2)
            self.assertEqual(lists[0]["name"], "Weekly Groceries")

    def test_get_shopping_list_detail(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "id": "list-1", "name": "Weekly Groceries",
                "listItems": [
                    {"id": "item-1", "display": "2 lbs tomatoes", "checked": False, "labelId": None},
                    {"id": "item-2", "display": "1 gal milk", "checked": True, "labelId": "lbl-dairy"},
                ],
            }
            MockSession.return_value.get.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            data = client.get_shopping_list("list-1")
            self.assertEqual(data["name"], "Weekly Groceries")
            self.assertEqual(len(data["listItems"]), 2)

    def test_create_shopping_list(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 201
            mock_resp.json.return_value = {"id": "new-list", "name": "Party"}
            MockSession.return_value.post.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            result = client.create_shopping_list("Party")
            self.assertEqual(result["id"], "new-list")

    def test_delete_shopping_list(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            MockSession.return_value.delete.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            client.delete_shopping_list("list-1")  # Should not raise

    def test_add_list_item(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 201
            mock_resp.json.return_value = {"id": "item-new", "note": "bread", "checked": False}
            MockSession.return_value.post.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            result = client.add_list_item("list-1", "bread")
            self.assertEqual(result["note"], "bread")

    def test_update_list_item(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {"id": "item-1", "checked": True}
            MockSession.return_value.put.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            result = client.update_list_item("item-1", {"id": "item-1", "checked": True})
            self.assertEqual(result["checked"], True)

    def test_delete_list_item(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            MockSession.return_value.delete.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            client.delete_list_item("item-1")  # Should not raise

    def test_add_recipe_to_list(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {}
            MockSession.return_value.post.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            client.add_recipe_to_list("list-1", "recipe-uuid")  # Should not raise
            MockSession.return_value.post.assert_called_once()
            call_url = MockSession.return_value.post.call_args[0][0]
            self.assertIn("list-1/recipe/recipe-uuid", call_url)

    def test_get_labels(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "page": 1, "per_page": 500, "total": 2, "total_pages": 1,
                "items": [
                    {"id": "lbl-1", "name": "Produce"},
                    {"id": "lbl-2", "name": "Dairy"},
                ],
            }
            MockSession.return_value.get.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            labels = client.get_labels()
            self.assertEqual(len(labels), 2)
            self.assertEqual(labels[0]["name"], "Produce")

    def test_delete_checked_items(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            list_resp = MagicMock()
            list_resp.status_code = 200
            list_resp.json.return_value = {
                "id": "list-1", "name": "Test",
                "listItems": [
                    {"id": "item-1", "checked": True},
                    {"id": "item-2", "checked": False},
                    {"id": "item-3", "checked": True},
                ],
            }
            delete_resp = MagicMock()
            delete_resp.status_code = 200
            MockSession.return_value.get.return_value = list_resp
            MockSession.return_value.delete.return_value = delete_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            count = client.delete_checked_items("list-1")
            self.assertEqual(count, 2)
            self.assertEqual(MockSession.return_value.delete.call_count, 2)

    def test_rename_shopping_list(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            get_resp = MagicMock()
            get_resp.status_code = 200
            get_resp.json.return_value = {"id": "list-1", "name": "Old Name", "listItems": []}
            put_resp = MagicMock()
            put_resp.status_code = 200
            MockSession.return_value.get.return_value = get_resp
            MockSession.return_value.put.return_value = put_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            client.rename_shopping_list("list-1", "New Name")
            MockSession.return_value.put.assert_called_once()
