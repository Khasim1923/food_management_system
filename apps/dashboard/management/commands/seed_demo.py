import random
from datetime import timedelta
from decimal import Decimal
from getpass import getpass

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.bookings.models import Attendance, Booking
from apps.dashboard.models import Waste
from apps.feedback.models import Feedback
from apps.inventory.models import Ingredient, Movement, Portion, Prediction
from apps.meals.models import Meal


class Command(BaseCommand):
    help = "Populate an empty demo database with simulated hostel data only."

    @transaction.atomic
    def handle(self, **options):
        if not settings.DEMO_MODE or User.objects.exists() or Meal.objects.exists():
            raise CommandError("Only use on a new empty database with DEMO_MODE=1.")
        pw = getpass("New shared demo password (12+ characters, demo accounts only): ")
        if len(pw) < 12:
            raise CommandError("Use at least 12 characters.")
        hashed = make_password(pw)
        staff = User.objects.create(
            username="kitchen", first_name="Lakshmi", role="kitchen", password=hashed
        )
        people = User.objects.bulk_create(
            [
                User(username=f"Y24CM{133+i}", first_name=name, password=hashed)
                for i, name in enumerate(
                    [
                        "Khasim",
                        "Ananya",
                        "Rahul",
                        "Sindhu",
                        "Nikhil",
                        "Sai",
                        "Fatima",
                        "Arjun",
                        "Deepthi",
                        "Ravi",
                        "Manoj",
                        "Keerthi",
                    ]
                    + [f"Student {j}" for j in range(13, 67)]
                )
            ]
        )
        items = []
        for name, unit, stock, price in [
            ("Rice", "kg", 26, 56),
            ("Toor dal", "kg", 9, 130),
            ("Cooking oil", "L", 5, 140),
            ("Vegetables", "kg", 4, 35),
            ("Wheat flour", "kg", 12, 45),
        ]:
            item = Ingredient.objects.create(
                name=name, unit=unit, stock=stock, minimum=5, price=price
            )
            Movement.objects.create(staff=staff, item=item, delta=stock)
            items.append(item)
        dishes = [
            [
                ("Idli & sambar", "Coconut chutney, tea"),
                ("Masala dosa", "Chutney, sambar"),
                ("Pesarattu", "Ginger chutney, tea"),
            ],
            [
                ("Andhra veg thali", "Rice, tomato dal, beans fry, curd & pickle"),
                ("Vegetable pulao", "Cucumber raita, dal & papad"),
                ("Lemon rice", "Potato fry, dal & curd"),
            ],
            [
                ("Chapati & curry", "Paneer masala, dal & salad"),
                ("Phulka & dal", "Mixed vegetables, curd"),
                ("Roti & chana", "Onion salad, curd"),
            ],
        ]
        rng = random.Random(42)
        today = timezone.localdate()
        for offset in range(-7, 7):
            day = today + timedelta(days=offset)
            for kind in [1, 2, 3]:
                name, sides = dishes[kind - 1][offset % 3]
                m = Meal.objects.create(
                    day=day,
                    slot_id=kind,
                    name=name,
                    sides=sides,
                    cost=[22, 48, 38][kind - 1],
                    chef_note="Freshly prepared campus favorites",
                    nonveg_name="Egg curry and rice" if day.weekday() in (2, 6) and kind == 2 else "",
                )
                amounts = [
                    [100, 30, 5, 40, 0],
                    [150, 50, 15, 100, 0],
                    [0, 45, 12, 90, 120],
                ][kind - 1]
                Portion.objects.bulk_create(
                    [
                        Portion(meal=m, item=item, per_person=Decimal(g) / 1000)
                        for item, g in zip(items, amounts)
                        if g
                    ]
                )
                if offset > 0:
                    continue
                n = rng.randint(40, 60)
                count = n - rng.randint(2, 8) if offset < 0 else [n - 3, 0, 0][kind - 1]
                group = people[:n] if offset < 0 or kind != 2 else people[1 : n + 1]
                chosen = Booking.objects.bulk_create(
                    [Booking(meal=m, student=u, attending=True, category="nonveg" if m.nonveg_name and rng.random() < .3 else "veg") for u in group]
                )
                others = [u for u in people if u not in group]
                Booking.objects.bulk_create([Booking(meal=m, student=u, attending=False) for u in others[:rng.randint(0,len(others))]])
                if offset == 0 and timezone.now() < m.window("serve")[0]:
                    count = 0
                if count:
                    attendance = Attendance.objects.bulk_create(
                        [Attendance(booking=b, staff=staff) for b in chosen[:count]]
                    )
                    stamp = min(timezone.now(), m.window("serve")[0] + timedelta(minutes=35))
                    Attendance.objects.filter(booking__meal=m).update(served=stamp)
                    Feedback.objects.bulk_create(
                        [
                            Feedback(
                                attendance=a,
                                rating=rng.randint(3, 5),
                                hygiene=rng.randint(3, 5),
                                quantity=rng.choice(
                                    ["Enough", "Enough", "Less", "Excess"]
                                ),
                            )
                            for a in attendance[1:9]
                        ]
                    )
                if offset < 0:
                    Prediction.objects.create(
                        meal=m,
                        bookings=n,
                        expected=n - 4,
                        planned=n + 3,
                        method="Simulated example",
                    )
                    Waste.objects.create(
                        meal=m,
                        staff=staff,
                        prepared=20,
                        served=Decimal(rng.randint(164, 192)) / 10,
                        reusable=Decimal(".4"),
                        plate=Decimal(rng.randint(2, 16)) / 10,
                        surplus_people=6, donated_people=2, ngo_name="Simulated partner",
                    )
        self.stdout.write(
            "Simulated demo ready. Student Y24CM133, staff kitchen. Create a separate admin with createsuperuser."
        )
