from datetime import datetime, timedelta
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.permissions import RuleError
from apps.bookings.consumption import monthly_summary
from apps.bookings.models import Attendance, Booking, MealReminder
from apps.bookings.reminders import run_once
from apps.bookings.services import choose
from apps.meals.models import Meal, Schedule


class MealRulesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user("Y24CM999", password="test-pass-strong")
        cls.staff = User.objects.create_user("kitchen-test", role="kitchen", password="test-pass-strong")
        cls.other = User.objects.create_user("Y24CM998", password="test-pass-strong")
        cls.admin = User.objects.create_superuser("admin-test", password="test-pass-strong")
        cls.today = timezone.localdate()
        cls.meal = Meal.objects.create(day=cls.today, slot=Schedule.objects.get(pk=1), name="Breakfast")
        cls.lunch = Meal.objects.create(day=cls.today, slot=Schedule.objects.get(pk=2), name="Lunch")

    @override_settings(DEMO_MODE=True)
    def test_cutoff_enforced_even_in_demo(self):
        start, close = self.meal.window("book")
        service, _ = self.meal.window("serve")
        self.assertEqual(close, service - timedelta(hours=2))
        self.assertEqual(timezone.localtime(start).hour, 0)
        self.assertFalse(self.meal.opened("book", start - timedelta(seconds=1)))
        self.assertTrue(self.meal.opened("book", start))
        self.assertTrue(self.meal.opened("book", close - timedelta(seconds=1)))
        self.assertFalse(self.meal.opened("book", close))
        self.assertFalse(self.meal.opened("book", service + timedelta(hours=1)))
        with patch("django.utils.timezone.now", return_value=close):
            with self.assertRaises(RuleError):
                choose(self.student, self.meal.pk, True)
        self.assertFalse(Booking.objects.filter(student=self.student, meal=self.meal).exists())

    def test_student_only_counts_verified_servings_in_month(self):
        meal = self.meal
        b = Booking.objects.create(student=self.student, meal=meal, attending=True)
        Attendance.objects.create(booking=b, staff=self.staff)
        Booking.objects.create(student=self.student, meal=self.lunch, attending=True)
        b2 = Booking.objects.create(student=self.other, meal=meal, attending=True)
        Attendance.objects.create(booking=b2, staff=self.staff)
        counts = monthly_summary(self.student)
        self.assertEqual((counts["total"], counts["breakfast"], counts["lunch"]), (1, 1, 0))
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("consumption")).status_code, 200)

    @override_settings(SMS_MODE="console")
    def test_reminders_only_for_undecided_and_no_duplicates(self):
        self.student.contact_number = "9000000000"
        self.student.sms_reminders_enabled = True
        self.student.save()
        Booking.objects.create(student=self.other, meal=self.meal, attending=False)
        _, close = self.meal.window("book")
        with patch("django.utils.timezone.now", return_value=close - timedelta(minutes=31)):
            self.assertEqual(run_once(lambda _: None)["created"], 0)
        with patch("django.utils.timezone.now", return_value=close - timedelta(minutes=30)):
            self.assertEqual(run_once(lambda _: None)["logged"], 1)
            self.assertEqual(run_once(lambda _: None)["created"], 0)
        self.assertEqual(MealReminder.objects.filter(student=self.student, meal=self.meal).count(), 1)
        self.assertFalse(MealReminder.objects.filter(student=self.other, meal=self.meal).exists())

    def test_admin_role_only(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("hostel_admin")).status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("hostel_admin")).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("hostel_admin")).status_code, 200)
