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
