# CHANGED:
# This is main project urls.py.

# WHY:
# Django checks this file first for every browser request.

# FLOW:
# Browser URL -> discussion_ai/urls.py -> gd_app/urls.py -> views.py

from django.contrib import admin
from django.urls import path, include


# CHANGED:
# urlpatterns stores main project URL routes.

# WHY:
# Django uses this list to decide which app/view should handle request.

urlpatterns = [
    # This line opens Django admin page.
    path("admin/", admin.site.urls),

    # CHANGED:
    # This sends all normal URLs to gd_app.

    # FLOW:
    # http://127.0.0.1:8000/ -> gd_app.urls
    path("", include("gd_app.urls")),
]