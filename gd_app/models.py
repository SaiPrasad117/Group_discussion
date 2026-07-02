# CHANGED:
# models.py defines database tables.

# WHY:
# We need to save user, topic, sides, chat history, scorecard, summary, and result.

from django.db import models


class Discussion(models.Model):
    # CHANGED:
    # This field stores user name.

    # WHY:
    # It appears in home, history, result, and leaderboard.

    user_name = models.CharField(max_length=100)


    # CHANGED:
    # This field stores GD topic.

    # WHY:
    # CrewAI uses topic to generate Moderator and Candidate responses.

    topic = models.CharField(max_length=255)


    # CHANGED:
    # This field stores user side: support or oppose.

    # WHY:
    # Candidate side logic depends on this.

    user_side = models.CharField(max_length=20)


    # CHANGED:
    # This field stores Candidate 1 side.

    # WHY:
    # Candidate 1 role changes dynamically.

    candidate1_side = models.CharField(max_length=20)


    # CHANGED:
    # This field stores Candidate 2 side.

    # WHY:
    # Candidate 2 role changes dynamically.

    candidate2_side = models.CharField(max_length=20)


    # CHANGED:
    # This JSON field stores all chat messages.

    # WHY:
    # Result page and summary need full discussion history.

    # This dictionary stores messages like:
    # {"speaker": "Moderator", "role": "moderator", "message": "Good morning..."}

    chat_history = models.JSONField(default=list, blank=True)


    # CHANGED:
    # This JSON field stores scorecard.

    # WHY:
    # Result page needs relevance, clarity, logic, examples, final score.

    scorecard = models.JSONField(default=dict, blank=True)


    # CHANGED:
    # This field stores final score out of 10.

    # WHY:
    # Leaderboard sorts users using final_score.

    final_score = models.FloatField(default=0.0)


    # CHANGED:
    # This stores reason for score.

    # WHY:
    # User can understand why score was given.

    score_reason = models.TextField(blank=True)


    # CHANGED:
    # This stores final GD summary.

    # WHY:
    # Result page shows final summary.

    summary = models.TextField(blank=True)


    # CHANGED:
    # This stores strengths.

    # WHY:
    # Result page shows what user did well.

    strengths = models.TextField(blank=True)


    # CHANGED:
    # This stores improvements.

    # WHY:
    # Result page shows where user can improve.

    improvements = models.TextField(blank=True)


    # CHANGED:
    # This checks whether GD is completed.

    # WHY:
    # History page can show Continue or View Result.

    is_completed = models.BooleanField(default=False)


    # CHANGED:
    # This stores created date/time automatically.

    # WHY:
    # History page needs discussion date.

    created_at = models.DateTimeField(auto_now_add=True)


    # CHANGED:
    # This stores last updated time automatically.

    # WHY:
    # Useful for tracking latest discussion changes.

    updated_at = models.DateTimeField(auto_now=True)


    def __str__(self):
        # CHANGED:
        # This controls admin display name.

        # WHY:
        # Admin should show user and topic instead of object id.

        return f"{self.user_name} - {self.topic}"