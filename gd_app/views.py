# CHANGED:
# views.py controls Django pages and APIs.

# WHY:
# This file handles:
# - Home page
# - GD room page
# - History page
# - Result page
# - User message API
# - End GD API
# - Score saving
# - Full conversation context for counter response scoring

import json
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import ensure_csrf_cookie

from .models import Discussion
from .crew import (
    assign_candidate_sides,
    generate_human_gd_opening,
    generate_human_gd_ai_responses,
    evaluate_discussion_score,
    is_stop_message,
)


def _get_user_transcript(chat_history):
    """
    CHANGED:
    This function extracts only human user messages.

    WHY:
    This is useful when we want only user speech.
    """

    # This list stores only user messages.
    lines = []

    # This loop checks each chat message.
    for msg in chat_history:

        # This condition checks whether message is from human user.
        if msg.get("is_user"):

            # This adds user message.
            lines.append(msg.get("message", ""))

    # This joins all user messages.
    return "\n".join(lines)


def _get_full_conversation(chat_history):
    """
    CHANGED:
    This function returns full GD conversation.

    WHY:
    Counter response needs full context.
    If evaluator sees only user messages, it cannot know what Participant 3 said.
    So we send Moderator, User, Participant 1, Participant 2,
    Participant 3, Participant 4, and Participant 5 messages together.
    """

    # This list stores full conversation lines.
    lines = []

    # This loop checks every saved message.
    for msg in chat_history:

        # This gets speaker name.
        speaker = msg.get("speaker", "")

        # This gets message text.
        message = msg.get("message", "")

        # This adds speaker and message together.
        lines.append(f"{speaker}: {message}")

    # This returns complete conversation.
    return "\n".join(lines)


@ensure_csrf_cookie
def home_view(request):
    """
    CHANGED:
    Home page starts Real GD.

    FLOW:
    GET  -> show home page.
    POST -> create discussion -> redirect to room page.
    """

    # This checks form submit.
    if request.method == "POST":

        # This gets user name.
        user_name = request.POST.get("user_name", "").strip()

        # This gets topic.
        topic = request.POST.get("topic", "").strip()

        # This keeps old side field for database compatibility.
        user_side = request.POST.get("user_side", "support").strip().lower()

        # This gives default user name.
        if not user_name:
            user_name = "Guest"

        # This gives default topic.
        if not topic:
            topic = "General Discussion"

        # This keeps old candidate fields compatible.
        candidate1_side, candidate2_side = assign_candidate_sides(user_side)

        # This creates Moderator opening only once.
        opening = generate_human_gd_opening(
            topic=topic,
            user_name=user_name,
            side=user_side
        )

        # This creates discussion row.
        discussion = Discussion.objects.create(
            user_name=user_name,
            topic=topic,
            user_side=user_side,
            candidate1_side=candidate1_side,
            candidate2_side=candidate2_side,
            chat_history=[
                {
                    "speaker": "Moderator",
                    "role": "moderator",
                    "message": opening,
                    "is_user": False
                }
            ]
        )

        # This redirects to GD room.
        return redirect("room", discussion_id=discussion.id)

    # This gets latest discussions.
    recent_discussions = Discussion.objects.order_by("-created_at")[:10]

    # This gets leaderboard.
    leaderboard = Discussion.objects.filter(is_completed=True).order_by("-final_score", "-created_at")[:10]

    # This renders home page.
    return render(request, "discussion_ai/home.html", {
        "recent_discussions": recent_discussions,
        "leaderboard": leaderboard,
    })


@ensure_csrf_cookie
def room_view(request, discussion_id):
    """
    CHANGED:
    This view shows Real GD room.
    """

    # This gets discussion object.
    discussion = get_object_or_404(Discussion, id=discussion_id)

    # This renders room page.
    return render(request, "discussion_ai/room.html", {
        "active_discussion": discussion,
    })


def history_view(request):
    """
    CHANGED:
    This view shows all old discussions.
    """

    # This gets all discussions newest first.
    discussions = Discussion.objects.order_by("-created_at")

    # This renders history page.
    return render(request, "discussion_ai/history.html", {
        "discussions": discussions,
    })


def result_view(request, discussion_id):
    """
    CHANGED:
    This view shows final GD result.
    """

    # This gets discussion object.
    discussion = get_object_or_404(Discussion, id=discussion_id)

    # This renders result page.
    return render(request, "discussion_ai/result.html", {
        "discussion": discussion,
    })


@require_POST
def gd_turn_view(request):
    """
    CHANGED:
    This API receives each user turn.

    FLOW:
    User speaks ->
    save User message ->
    generate Participant replies ->
    save Participant messages ->
    send FULL conversation to evaluator ->
    save scorecard.
    """

    try:
        # This converts JSON body into Python dictionary.
        data = json.loads(request.body)

        # This gets discussion id.
        discussion_id = data.get("discussion_id")

        # This gets user message.
        user_message = data.get("user_message", "").strip()

        # This checks missing discussion id.
        if not discussion_id:
            return JsonResponse({"error": "discussion_id missing"}, status=400)

        # This checks empty user message.
        if not user_message:
            return JsonResponse({"error": "No data from user side"}, status=400)

        # This gets discussion object.
        discussion = get_object_or_404(Discussion, id=discussion_id)

        # This checks already completed discussion.
        if discussion.is_completed:
            return JsonResponse({
                "stopped": True,
                "redirect_url": f"/result/{discussion.id}/"
            })

        # CHANGED:
        # Real GD user is saved as User, not Candidate 1 / Candidate 2.
        user_speaker = "User"

        # CHANGED:
        # User role is human_user.
        user_role = "human_user"

        # This saves user message.
        discussion.chat_history.append({
            "speaker": user_speaker,
            "role": user_role,
            "message": user_message,
            "is_user": True
        })

        # This checks stop/end/exit.
        if is_stop_message(user_message):
            return _finish_discussion(discussion)

        # This counts user turns.
        user_turn_count = sum(
            1 for msg in discussion.chat_history
            if msg.get("is_user")
        )

        # This checks first user turn.
        is_first_turn = user_turn_count == 1

        # This generates Participant 1 to Participant 5 replies.
        crew_result = generate_human_gd_ai_responses(
            topic=discussion.topic,
            user_message=user_message,
            user_name=discussion.user_name,
            side=discussion.user_side,
            is_first_turn=is_first_turn,
            turn_count=user_turn_count
        )

        # This checks if crew stopped.
        if crew_result.get("stopped"):
            return _finish_discussion(discussion)

        # This gets AI participant messages.
        ai_messages = crew_result.get("messages", [])

        # This saves participant messages.
        for msg in ai_messages:

            # This marks message as AI participant.
            msg["is_user"] = False

            # This appends message to chat history.
            discussion.chat_history.append(msg)

        # CHANGED:
        # Use full conversation, not only user transcript.

        # WHY:
        # Counter response score needs to see Participant 3 opposing point.
        # Example:
        # User says "as Participant 3 said..."
        # Evaluator must know what Participant 3 said before scoring.
        full_conversation = _get_full_conversation(discussion.chat_history)

        # This evaluates score using full context.
        scorecard = evaluate_discussion_score(
            topic=discussion.topic,
            transcript=full_conversation,
            user_name=discussion.user_name,
            side=discussion.user_side
        )

        # This saves scorecard.
        discussion.scorecard = scorecard

        # This saves final score.
        discussion.final_score = scorecard.get("final_score", 0)

        # This saves score reason.
        discussion.score_reason = scorecard.get("reason", "")

        # This saves strengths.
        discussion.strengths = scorecard.get("strengths", "")

        # This saves improvements.
        discussion.improvements = scorecard.get("improvements", "")

        # This saves discussion.
        discussion.save()

        # This returns participant messages to frontend.
        return JsonResponse({
            "stopped": False,
            "messages": ai_messages,
            "scorecard": scorecard
        })

    except Exception as e:

        # This returns backend error.
        return JsonResponse({"error": str(e)}, status=500)


@require_POST
def end_gd_view(request):
    """
    CHANGED:
    This API ends GD.
    """

    try:
        # This reads request body.
        data = json.loads(request.body)

        # This gets discussion id.
        discussion_id = data.get("discussion_id")

        # This gets discussion object.
        discussion = get_object_or_404(Discussion, id=discussion_id)

        # This finishes discussion.
        return _finish_discussion(discussion)

    except Exception as e:

        # This returns backend error.
        return JsonResponse({"error": str(e)}, status=500)


def _finish_discussion(discussion):
    """
    CHANGED:
    This finalizes Real GD.

    WHY:
    Result should score only User, but evaluator needs full conversation
    to understand counter response.
    """

    # This checks if scorecard is missing.
    if not discussion.scorecard:

        # CHANGED:
        # Use full conversation for final evaluation also.
        full_conversation = _get_full_conversation(discussion.chat_history)

        # This evaluates score.
        scorecard = evaluate_discussion_score(
            topic=discussion.topic,
            transcript=full_conversation,
            user_name=discussion.user_name,
            side=discussion.user_side
        )

        # This saves scorecard.
        discussion.scorecard = scorecard

        # This saves final score.
        discussion.final_score = scorecard.get("final_score", 0)

        # This saves reason.
        discussion.score_reason = scorecard.get("reason", "")

        # This saves strengths.
        discussion.strengths = scorecard.get("strengths", "")

        # This saves improvements.
        discussion.improvements = scorecard.get("improvements", "")

    # This creates final summary.
    discussion.summary = (
        f"The GD has been completed. {discussion.user_name} participated as the human user "
        f"on the topic '{discussion.topic}'. "
        "The discussion history contains the Moderator opening, User messages, and responses from "
        "Participant 1, Participant 2, Participant 3, Participant 4, and Participant 5."
    )

    # This marks discussion completed.
    discussion.is_completed = True

    # This saves discussion.
    discussion.save()

    # This redirects to result page.
    return JsonResponse({
        "stopped": True,
        "redirect_url": f"/result/{discussion.id}/"
    })