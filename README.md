# Recipe Manager

A PySide6 desktop app for managing recipes, meal plans, and shopping lists through a self-hosted [Mealie](https://mealie.io) instance.

```
┌──────────┬─────────────────────────────┐
│          │                             │
│ Recipes  │   Main Content Area         │
│ Meal Plan│   (changes per section)     │
│ Shopping │                             │
│          │                             │
│          │                             │
│ Settings │                             │
└──────────┴─────────────────────────────┘
```

## Features

**Recipes**
- Browse, search, and filter recipes by name or tag
- View full recipe details with image, ingredients, and directions
- Add recipes manually or import from URL (uses Mealie's scraper)
- Edit and delete recipes

**Meal Planning**
- Weekly calendar grid (Mon-Sun) with breakfast, lunch, dinner, and snack slots
- Assign recipes to meal slots via a searchable recipe picker
- Navigate between weeks, jump to today
- Random recipe suggestion for empty slots

**Shopping Lists**
- Multiple named shopping lists with create, rename, and delete
- Generate a shopping list from a meal plan week (append, replace, or new list)
- Add a recipe's ingredients to any list from the detail view
- Manual item entry for items not tied to a recipe
- Items grouped by food category with an "Other" bucket
- Check/uncheck items with strikethrough, clear completed in bulk

## Requirements

- Python 3.10+
- A running [Mealie](https://mealie.io) instance
- Mealie API token ([how to create one](https://docs.mealie.io/documentation/getting-started/api-usage/))

## Setup

```bash
git clone https://github.com/klauerk/recipe-app.git
cd recipe-app
pip install -r requirements.txt
python main.py
```

On first launch, the app opens the Settings page. Enter your Mealie URL and API token, then click **Test Connection** and **Save**.

## Project Structure

```
recipe-app/
├── main.py                          # Entry point and view wiring
├── config.py                        # Config loading and saving
├── config.json                      # Mealie connection settings (created on first run)
├── requirements.txt                 # PySide6, requests
├── api/
│   └── mealie_client.py             # Mealie REST API wrapper
├── views/
│   ├── main_window.py               # Sidebar + stacked content area
│   ├── recipe_list.py               # Search and filter panel
│   ├── recipe_detail.py             # Recipe detail display
│   ├── recipe_form.py               # Add/edit form with URL import
│   ├── meal_plan_view.py            # Weekly calendar grid
│   ├── recipe_picker_dialog.py      # Recipe search/select modal
│   ├── shopping_list_view.py        # Shopping list with grouped items
│   ├── list_picker_dialog.py        # Shopping list selection modal
│   ├── generate_choice_dialog.py    # Append/Replace/New choice modal
│   └── settings_view.py             # Connection settings
└── tests/
    ├── test_mealie_client.py        # API client tests (mocked HTTP)
    ├── test_recipe_list.py          # Search/filter logic tests
    ├── test_recipe_picker.py        # Recipe picker dialog tests
    ├── test_shopping_list_view.py   # Grouping/sorting function tests
    └── test_list_picker.py          # List picker dialog tests
```

## Running Tests

```bash
python -m pytest tests/ -v
```

## Tech Stack

- **PySide6** — Qt6 Python bindings (UI)
- **requests** — HTTP client for Mealie API
- **Mealie REST API** — single source of truth for all data (no local database)
