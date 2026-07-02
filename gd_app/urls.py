# CHANGED:
# This file connects browser URLs to views.py functions.

# WHY:
# We need separate pages for Home, GD Room, History, Result, and APIs.

from django.urls import path
from . import views


# FLOW:
# main urls.py -> gd_app/urls.py -> views.py

urlpatterns = [
    # This shows Home page with form, recent discussions, and leaderboard.
    path("", views.home_view, name="home"),

    # CHANGED:
    # This shows only GD room after user submits form.

    # WHY:
    # User should not stay on Home page after starting GD.
    path("room/<int:discussion_id>/", views.room_view, name="room"),

    # This shows all old discussions.
    path("history/", views.history_view, name="history"),

    # This shows final result.
    path("result/<int:discussion_id>/", views.result_view, name="result"),

    # This API receives every user turn from JavaScript.
    path("api/gd-turn/", views.gd_turn_view, name="gd_turn"),

    # This API ends GD.
    path("api/end-gd/", views.end_gd_view, name="end_gd"),
]