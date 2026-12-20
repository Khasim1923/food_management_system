from django.contrib import admin

from apps.accounts.admin import KeepHistory, ReadOnly
from apps.inventory.models import Ingredient, Movement, Portion, Prediction


@admin.register(Ingredient)
class StockAdmin(KeepHistory):
    list_display = ["name", "unit", "stock", "minimum", "price", "expiry"]

    def get_readonly_fields(self, request, obj=None):
        return ["stock", "unit"] if obj else ["stock"]


admin.site.register([Portion, Movement, Prediction], ReadOnly)
