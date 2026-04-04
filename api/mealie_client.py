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
            if page >= data["total_pages"]:
                break
            page += 1
        return all_recipes

    def get_recipe(self, slug: str) -> dict:
        """Fetch full recipe detail by slug."""
        resp = self.session.get(
            f"{self.base_url}/api/recipes/{slug}",
            timeout=self.TIMEOUT,
        )
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to fetch recipe '{slug}': {resp.status_code}")
        return resp.json()

    def create_recipe(self, name: str) -> str:
        """Create a new recipe with just a name. Returns the slug."""
        resp = self.session.post(
            f"{self.base_url}/api/recipes",
            json={"name": name},
            timeout=self.TIMEOUT,
        )
        if resp.status_code != 201:
            raise MealieApiError(f"Failed to create recipe: {resp.status_code}")
        return resp.json()

    def update_recipe(self, slug: str, data: dict) -> None:
        """Update a recipe by slug. Fetches current recipe, merges data, PUTs full object."""
        current = self.get_recipe(slug)
        current.update(data)
        resp = self.session.put(
            f"{self.base_url}/api/recipes/{slug}",
            json=current,
            timeout=self.TIMEOUT,
        )
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to update recipe '{slug}': {resp.status_code}")

    def delete_recipe(self, slug: str) -> None:
        """Delete a recipe by slug."""
        resp = self.session.delete(
            f"{self.base_url}/api/recipes/{slug}",
            timeout=self.TIMEOUT,
        )
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to delete recipe '{slug}': {resp.status_code}")

    def import_from_url(self, url: str) -> str:
        """Import a recipe by URL using Mealie's scraper. Returns the slug."""
        resp = self.session.post(
            f"{self.base_url}/api/recipes/create-url",
            json={"url": url, "includeTags": False},
            timeout=self.TIMEOUT,
        )
        if resp.status_code != 201:
            raise MealieApiError(f"Failed to import recipe from URL: {resp.status_code}")
        return resp.json()

    def get_tags(self) -> list[dict]:
        """Fetch all tags."""
        resp = self.session.get(
            f"{self.base_url}/api/organizers/tags",
            timeout=self.TIMEOUT,
        )
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to fetch tags: {resp.status_code}")
        data = resp.json()
        return data.get("items", data) if isinstance(data, dict) else data

    def get_categories(self) -> list[dict]:
        """Fetch all categories."""
        resp = self.session.get(
            f"{self.base_url}/api/organizers/categories",
            timeout=self.TIMEOUT,
        )
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to fetch categories: {resp.status_code}")
        data = resp.json()
        return data.get("items", data) if isinstance(data, dict) else data

    def get_image_url(self, recipe_id: str) -> str:
        """Build the image URL for a recipe."""
        return f"{self.base_url}/api/media/recipes/{recipe_id}/images/min-original.webp"

    def get_mealplan(self, start_date: str, end_date: str) -> list[dict]:
        """Fetch meal plan entries for a date range (YYYY-MM-DD)."""
        resp = self.session.get(
            f"{self.base_url}/api/households/mealplans",
            params={"start_date": start_date, "end_date": end_date, "perPage": 200},
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to fetch meal plan: {resp.status_code}")
        return resp.json()["items"]

    def create_mealplan_entry(self, date: str, entry_type: str,
                              recipe_id: str = None, title: str = "",
                              text: str = "") -> dict:
        """Create a meal plan entry. Returns the created entry."""
        resp = self.session.post(
            f"{self.base_url}/api/households/mealplans",
            json={
                "date": date,
                "entryType": entry_type,
                "title": title,
                "text": text,
                "recipeId": recipe_id,
            },
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 201:
            raise MealieApiError(f"Failed to create meal plan entry: {resp.status_code}")
        return resp.json()

    def delete_mealplan_entry(self, entry_id: int) -> None:
        """Delete a meal plan entry by ID."""
        resp = self.session.delete(
            f"{self.base_url}/api/households/mealplans/{entry_id}",
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to delete meal plan entry: {resp.status_code}")
