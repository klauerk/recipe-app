import requests


class MealieApiError(Exception):
    """Raised when a Mealie API call fails."""
    pass


class MealieAuthError(MealieApiError):
    """Raised on 401 authentication failures."""
    pass


class MealieClient:
    TIMEOUT = 10

    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json",
        })

    def _check_auth(self, resp):
        """Raise MealieAuthError on 401 responses."""
        if resp.status_code == 401:
            raise MealieAuthError("Authentication failed. Check your API token.")

    def check_connection(self) -> bool:
        """Test connectivity by hitting the user endpoint."""
        try:
            resp = self.session.get(
                f"{self.base_url}/api/users/self",
                timeout=self.TIMEOUT,
            )
            return resp.status_code == 200
        except Exception:
            return False

    def get_recipes_page(self, page: int = 1, per_page: int = 50) -> dict:
        """Fetch one page of recipe summaries."""
        resp = self.session.get(
            f"{self.base_url}/api/recipes",
            params={"page": page, "perPage": per_page},
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to fetch recipes: {resp.status_code}")
        return resp.json()

    def get_all_recipes(self) -> list[dict]:
        """Fetch all recipe summaries, paginating automatically."""
        all_recipes = []
        page = 1
        while True:
            data = self.get_recipes_page(page=page, per_page=50)
            all_recipes.extend(data["items"])
            if page >= data["totalPages"]:
                break
            page += 1
        return all_recipes
