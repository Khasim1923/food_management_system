from django.contrib import admin

from apps.accounts.admin import ReadOnly
from apps.feedback.models import Feedback

admin.site.register([Feedback], ReadOnly)
