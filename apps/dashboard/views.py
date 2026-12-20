import csv
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from apps.accounts.permissions import access, require
from apps.accounts.services import say, students
from apps.dashboard.forms import WasteForm, SurplusForm
from apps.accounts.models import User
from apps.bookings.models import Booking
from apps.bookings.consumption import monthly_summary
from apps.feedback.models import Feedback
from apps.dashboard.models import Waste
from apps.meals.services import cards, kitchen_data, lock
from apps.meals.services import meals as meals_with_counts
from apps.meals.services import selected


def daily_summary(day):
    rows = list(meals_with_counts().filter(day=day))
    active_students = students().count()
    student_count = Booking.objects.filter(meal__day=day, attending=True, student__is_active=True).values("student_id").distinct().count()
    feedback = Feedback.objects.filter(attendance__booking__meal__day=day).aggregate(taste=Avg("rating"), hygiene=Avg("hygiene"), responses=Count("pk"))
    booked = sum(m.booked for m in rows)
    skips = sum(m.skipped for m in rows)
    savings = sum(m.skipped * m.cost for m in rows)
    for m in rows:
        m.is_open = m.opened("book")
        m.buffer = min(max(0, active_students - m.booked), (m.booked * 3 + 99) // 100)
        m.recommended = m.booked + m.buffer
    return dict(rows=rows, active_students=active_students, student_count=student_count,
                participation=round(student_count * 100 / active_students, 1) if active_students else 0,
                booked=booked, skips=skips, savings=savings,
                meal_counts={m.slot_id: m.booked for m in rows}, **feedback)


def analytics(day):
    start = day - timedelta(days=6)
    values = {start+timedelta(days=i): {"date": (start+timedelta(days=i)).strftime("%a %d"), "meals": [0,0,0], "cooked": 0.0, "discarded": 0.0} for i in range(7)}
    donated = surplus = 0
    for m in meals_with_counts().filter(day__range=(start, day)):
        entry = values[m.day]
        entry["meals"][m.slot_id-1] = m.booked
        if hasattr(m, "waste"):
            w = m.waste
            entry["cooked"] += float(w.prepared)
            entry["discarded"] += float(w.discarded)
            donated += w.donated_people
            surplus += w.surplus_people
    for v in values.values():
        v["waste"] = round(100*v["discarded"]/v["cooked"], 1) if v["cooked"] else None
    cooked = sum(v["cooked"] for v in values.values())
    discarded = sum(v["discarded"] for v in values.values())
    return dict(chart_data=list(values.values()), week_rate=round(discarded*100/cooked,1) if cooked else None,
                donated=donated, surplus=surplus, donated_pct=round(donated*100/surplus,1) if surplus else 0)


def landing(request):
    day = timezone.localdate()
    return render(request, "dashboard/landing.html", daily_summary(day))


@login_required
def home(r):
    today = timezone.localdate()
    if r.user.kitchen:
        day = selected(r)
        stats = daily_summary(day)
        selected_students = students().filter(booking__attending=True, booking__meal__day=day).exclude(allergies="").distinct()
        return render(r, "dashboard/kitchen.html", dict(day=day, **stats, **analytics(day),
            allergies=selected_students, veg=sum(m.veg for m in stats["rows"]),
            nonveg=sum(m.nonveg for m in stats["rows"]),
            served=sum(m.collected for m in stats["rows"])))
    rows = cards(r.user, today, today + timedelta(days=1))
    focus = next((m for m in rows if m.available and not m.choice), None)
    if not focus:
        focus = next(
            (
                m
                for m in rows
                if m.choice
                and m.choice.attending
                and not m.eaten
                and m.window("serve")[1] > timezone.now()
            ),
            None,
        )
    if not focus:
        focus = next((m for m in rows if m.next_open), None)
    return render(
        r,
        "dashboard/student.html",
        {"rows": [m for m in rows if m.day == today], "focus": focus, "month_summary": monthly_summary(r.user)},
    )


@access("kitchen")
@transaction.atomic
def waste(r):
    ctx = kitchen_data(r)
    m = ctx["m"]
    form = WasteForm()
    if m and r.method == "POST":
        if r.POST.get("action") == "surplus":
            require(str(m.pk) == r.POST.get("meal"), "Select the meal again.")
            entry = Waste.objects.select_for_update().filter(meal=m).first()
            require(entry, "Record waste first.")
            surplus_form = SurplusForm(r.POST, instance=entry)
            if surplus_form.is_valid():
                surplus_form.save()
                messages.success(r, "Surplus distribution record updated.")
                return redirect(r.get_full_path())
            return render(r, "dashboard/waste.html", dict(**ctx, form=form, surplus_form=surplus_form))
        require(
            str(m.pk) == r.POST.get("meal") and m.day <= timezone.localdate(),
            "Choose today's meal or a past one.",
        )
        obj = lock(m.pk)
        require(not hasattr(obj, "waste"), "Meal already closed.")
        form = WasteForm(r.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.meal = obj
            entry.staff = r.user
            entry.save()
            messages.success(
                r, say(r, "Meal closed. Waste recorded.", "వ్యర్థాలు నమోదు అయ్యాయి.")
            )
            return redirect(r.get_full_path())
    surplus_form = SurplusForm(instance=m.waste) if m and hasattr(m, "waste") else None
    return render(r, "dashboard/waste.html", dict(**ctx, form=form, surplus_form=surplus_form))


@access("kitchen")
def reports(r):
    end = selected(r)
    days = 30 if r.GET.get("range") == "30" else 7
    start = end - timedelta(days=days - 1)
    meals = (
        meals_with_counts()
        .filter(day__range=(start, end))
        .prefetch_related("prediction_set")
    )
    data = {start + timedelta(days=i): dict(kg=0, cooked=0, n=0) for i in range(days)}
    lost = 0
    scores = {}
    for m in meals:
        m.pred = max(m.prediction_set.all(), key=lambda p: p.pk, default=None)
        if hasattr(m, "waste"):
            w = m.waste
            row = data[m.day]
            row["n"] += 1
            row["kg"] += w.discarded
            row["cooked"] += w.prepared
            lost += m.cost * m.booked * w.percent / 100
            if m.booked:
                scores.setdefault(m.name, []).append(
                    100 * (m.collected / m.booked) * 0.6 + float(100 - w.percent) * 0.4
                )
    if "csv" in r.GET:
        response = HttpResponse(
            content_type="text/csv",
            headers={
                "Content-Disposition": 'attachment; filename="smart-food-management-system.csv"'
            },
        )
        out = csv.writer(response)
        out.writerow(
            [
                "Day",
                "Meal",
                "Booked",
                "Estimated",
                "Served",
                "Cooked kg",
                "Unserved kg",
                "Reusable kg",
                "Plate kg",
                "Discarded kg",
            ]
        )
        for m in meals:
            w = getattr(m, "waste", None)
            out.writerow(
                [
                    m.day,
                    m.kind,
                    m.booked,
                    m.pred.expected if m.pred else "",
                    m.collected,
                ]
                + (
                    [w.prepared, w.leftover, w.reusable, w.plate, w.discarded]
                    if w
                    else [""] * 5
                )
            )
        return response
    cooked = sum(x["cooked"] for x in data.values())
    kg = sum(x["kg"] for x in data.values())
    for row in data.values():
        row["pct"] = round(100 * row["kg"] / row["cooked"], 1) if row["cooked"] else 0
    ranking = sorted(
        [(round(sum(v) / len(v)), name) for name, v in scores.items()], reverse=True
    )
    return render(
        r,
        "dashboard/reports.html",
        dict(
            rows=meals,
            data=data,
            days=days,
            day=end,
            kg=kg,
            cooked=cooked,
            lost=lost,
            ranking=ranking[:3],
            percent=round(100 * kg / cooked, 1) if cooked else None,
        ),
    )


@access("kitchen")
def prep_overview(r):
    day = selected(r)
    return render(r, "dashboard/prep.html", dict(day=day, **daily_summary(day)))


def csv_cell(value):
    # Prevent formulas when a CSV is opened in spreadsheet software.
    value = str(value)
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


@access("kitchen")
def export_data(r, kind):
    from django.http import Http404
    response = HttpResponse(content_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{kind}.csv"'})
    writer = csv.writer(response)
    if kind == "students":
        writer.writerow(["Registration", "Name", "Active"])
        for student in students():
            writer.writerow([csv_cell(student.username), csv_cell(student.display), student.is_active])
    elif kind == "bookings":
        writer.writerow(["Registration", "Date", "Meal", "Booked", "Category"])
        for b in Booking.objects.select_related("student", "meal__slot"):
            writer.writerow([csv_cell(b.student.username), b.meal.day, b.meal.kind, b.attending, b.category])
    elif kind == "surveys":
        writer.writerow(["Date", "Meal", "Taste", "Hygiene", "Portion", "Sentiment", "Comment"])
        for f in Feedback.objects.select_related("attendance__booking__meal__slot"):
            meal = f.attendance.booking.meal
            writer.writerow([meal.day, meal.kind, f.rating, f.hygiene, f.quantity, f.sentiment, csv_cell(f.comment)])
    elif kind == "waste":
        writer.writerow(["Date", "Meal", "Cooked kg", "Discarded kg", "Safe surplus portions", "Distributed portions", "Recipient"])
        for w in Waste.objects.select_related("meal__slot"):
            writer.writerow([w.meal.day, w.meal.kind, w.prepared, w.discarded, w.surplus_people, w.donated_people, csv_cell(w.ngo_name)])
    else:
        raise Http404
    return response
