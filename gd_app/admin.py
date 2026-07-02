# CHANGED:
# admin.py registers model in Django admin.

# WHY:
# You can view saved discussions in admin panel.

from django.contrib import admin
from .models import Discussion


# CHANGED:
# This registers Discussion model.

# FLOW:
# /admin/ -> GD discussions visible.

admin.site.register(Discussion)