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
                "page": 1, "totalPages": 2,
                "items": [{"slug": "recipe-1", "name": "Recipe 1"}],
            }
            page2 = MagicMock()
            page2.status_code = 200
            page2.json.return_value = {
                "page": 2, "totalPages": 2,
                "items": [{"slug": "recipe-2", "name": "Recipe 2"}],
            }
            MockSession.return_value.get.side_effect = [page1, page2]
            client = MealieClient("http://localhost:3000", "fake-token")
            recipes = client.get_all_recipes()
            self.assertEqual(len(recipes), 2)
            self.assertEqual(recipes[0]["slug"], "recipe-1")
            self.assertEqual(recipes[1]["slug"], "recipe-2")
