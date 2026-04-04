import unittest
from datetime import date, timedelta
from views.meal_plan_view import MealPlanView
from PySide6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])


class TestMealPlanDateLogic(unittest.TestCase):

    def test_week_start_is_monday(self):
        view = MealPlanView(mealie_client=None)
        self.assertEqual(view._week_start.weekday(), 0)  # 0 = Monday

    def test_navigate_forward(self):
        view = MealPlanView(mealie_client=None)
        original = view._week_start
        view._next_week()
        self.assertEqual(view._week_start, original + timedelta(days=7))

    def test_navigate_backward(self):
        view = MealPlanView(mealie_client=None)
        original = view._week_start
        view._prev_week()
        self.assertEqual(view._week_start, original - timedelta(days=7))

    def test_week_dates_returns_seven_days(self):
        view = MealPlanView(mealie_client=None)
        dates = view._week_dates()
        self.assertEqual(len(dates), 7)
        self.assertEqual(dates[0].weekday(), 0)  # Monday
        self.assertEqual(dates[6].weekday(), 6)  # Sunday

    def test_today_button_resets_to_current_week(self):
        view = MealPlanView(mealie_client=None)
        view._next_week()
        view._next_week()
        view._go_today()
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        self.assertEqual(view._week_start, monday)
