from django.contrib import admin

from apps.accounts.admin import ReadOnly
from apps.dashboard.models import Waste

admin.site.register([Waste], ReadOnly)
