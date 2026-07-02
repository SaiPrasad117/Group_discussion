# CHANGED:
# This file controls CrewAI + Groq logic for Real Group Discussion.

# WHY:
# Moderator should introduce only once.
# After user speaks, Participant 1 to Participant 5 should discuss directly.
# One LLM call is used per user turn to avoid Groq rate-limit errors.

import os
import re
import time
from datetime import datetime
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process, LLM


# CHANGED:
# This loads GROQ_API_KEY from .env file.
load_dotenv()


# CHANGED:
# These words immediately stop the discussion.
STOP_WORDS = ["stop", "end", "exit", "finish", "quit"]


def get_llm():
    """
    CHANGED:
    This function creates Groq LLM object.

    WHY:
    max_tokens is controlled to reduce rate-limit issue.
    """

    # This gets Groq API key from .env file.
    groq_api_key = os.getenv("GROQ_API_KEY")

    # This checks whether API key is missing.
    if not groq_api_key:
        raise ValueError("GROQ_API_KEY not found in .env file")

    # This returns Groq LLM configuration.
    return LLM(
        model="groq/llama-3.1-8b-instant",
        api_key=groq_api_key,
        max_tokens=700,
        temperature=0.6
    )


def run_crew_with_retry(crew, retries=2):
    """
    CHANGED:
    This function retries CrewAI when Groq rate limit happens.
    """

    # This loop runs crew with retry attempts.
    for attempt in range(retries + 1):

        # This tries to run CrewAI.
        try:
            return crew.kickoff()

        # This catches any CrewAI or Groq error.
        except Exception as e:

            # This converts error to string.
            error_text = str(e)

            # This checks Groq rate-limit error.
            if "rate_limit_exceeded" in error_text or "RateLimitError" in error_text:

                # This extracts retry time from error message.
                match = re.search(
                    r"try again in\s*([\d.]+)s",
                    error_text,
                    re.IGNORECASE
                )

                # This sets wait time.
                wait_seconds = float(match.group(1)) if match else 12.0

                # This retries if retry count remains.
                if attempt < retries:
                    print(f"Rate limit hit. Retrying after {wait_seconds + 1:.2f} seconds...")
                    time.sleep(wait_seconds + 1)
                    continue

            # This raises error if retry cannot solve it.
            raise


def is_stop_message(user_message):
    """
    CHANGED:
    This function checks whether user wants to stop GD.
    """

    # This converts user message to lowercase.
    text = user_message.lower().strip()

    # This checks whether any stop word exists.
    return any(word in text for word in STOP_WORDS)


def get_time_based_greeting():
    """
    CHANGED:
    This function returns time-based greeting.
    """

    # This gets current hour.
    hour = datetime.now().hour

    # This returns morning greeting.
    if 5 <= hour < 12:
        return "Good morning"

    # This returns afternoon greeting.
    if 12 <= hour < 17:
        return "Good afternoon"

    # This returns evening greeting.
    return "Good evening"


def assign_candidate_sides(user_side):
    """
    CHANGED:
    This function is kept for views.py and models.py compatibility.

    WHY:
    Existing database has candidate1_side and candidate2_side fields.
    Real GD uses User + Participant 1 to Participant 5.
    """

    # This keeps old field compatible.
    candidate1_side = "support"

    # This keeps old field compatible.
    candidate2_side = "oppose"

    # This returns old field values.
    return candidate1_side, candidate2_side


def generate_human_gd_opening(topic, user_name="", side=""):
    """
    CHANGED:
    This function generates Moderator opening only once.

    WHY:
    In real GD, Moderator introduces the topic at the beginning only.
    """

    # This creates LLM object.
    llm = get_llm()

    # This cleans user name.
    user_name = user_name.strip() if user_name else "Guest"

    # This cleans topic.
    topic = topic.strip()

    # This gets greeting.
    greeting = get_time_based_greeting()

    # This creates Moderator agent.
    moderator = Agent(
        role="Moderator",
        goal=f"Open a real group discussion on: {topic}",
        backstory="Professional GD moderator who introduces topic only once.",
        llm=llm,
        verbose=True
    )

    # This creates Moderator opening task.
    opening_task = Task(
        description=f"""
        Topic: {topic}
        User Name: {user_name}
        Greeting: {greeting}

        STRICT RULES:
        1. Start exactly with: {greeting}, {user_name}.
        2. Welcome the user to the real group discussion.
        3. Introduce the topic briefly.
        4. Explain the flow shortly:
           User speaks first.
        5. Ask the user to start.
        6. Do not speak again after this opening.
        7. Maximum 3 lines.
        """,
        expected_output="Short Moderator opening.",
        agent=moderator
    )

    # This creates Crew only for Moderator opening.
    crew = Crew(
        agents=[moderator],
        tasks=[opening_task],
        process=Process.sequential,
        verbose=True
    )

    # This runs CrewAI.
    result = run_crew_with_retry(crew)

    # This returns generated opening.
    if result:
        return str(result)

    # This fallback runs if LLM output is empty.
    return (
        f"{greeting}, {user_name}. Welcome to the group discussion on '{topic}'. "
        "You will speak first, then five participants will share different views. "
        "Please start with your first point."
    )


def generate_human_gd_ai_responses(topic, user_message, user_name="", side="", is_first_turn=False, turn_count=0):
    """
    CHANGED:
    This function creates participant replies only.

    FLOW:
    User speaks.
    Participant 1 adds point.
    Participant 2 adds practical angle.
    Participant 3 gives oppose point.
    Participant 4 adds practical angle.
    Participant 5 gives balanced view.
    Then system waits for user again.

    IMPORTANT:
    Moderator is not included here.
    Moderator already spoke in generate_human_gd_opening().
    """

    # This stops GD if user typed stop/end/exit.
    if is_stop_message(user_message):
        return {"stopped": True, "messages": []}

    # This creates LLM object.
    llm = get_llm()

    # This cleans topic.
    topic = topic.strip()

    # This cleans user message.
    user_message = user_message.strip()

    # This cleans user name.
    user_name = user_name.strip() if user_name else "Guest"

    # This single agent generates all participant responses.
    gd_round_agent = Agent(
        role="Real GD Participant Controller",
        goal="Generate real group discussion responses from five AI participants.",
        backstory="Expert GD simulator. Moderator does not interfere after opening.",
        llm=llm,
        verbose=True
    )

    # This single task asks all participants to reply.
    gd_round_task = Task(
        description=f"""
        Topic: {topic}
        User Name: {user_name}
        User said:
        {user_message}

        Generate exactly this format only:

        PARTICIPANT_1:
        <3 short lines adding a strong point connected to user's message>

        PARTICIPANT_2:
        <3 short lines adding a practical real-world angle>

        PARTICIPANT_3:
        <3 short lines giving respectful opposing point>

        PARTICIPANT_4:
        <3 short lines adding another practical angle with example>

        PARTICIPANT_5:
        <3 short lines giving balanced view>

        STRICT RULES:
        - Do not include Moderator.
        - Do not greet.
        - Do not restart topic introduction.
        - Do not ask the user to continue.
        - Each participant must write around 3 short lines.
        - Keep it natural like real group discussion.
        - Use clear explanation, not one-line answers.
        - Output only PARTICIPANT_1 to PARTICIPANT_5.
        """,
        expected_output="Five participant responses with 3-line explanations.",
        agent=gd_round_agent
    )

    # This creates Crew with one agent and one task.
    crew = Crew(
        agents=[gd_round_agent],
        tasks=[gd_round_task],
        process=Process.sequential,
        verbose=True
    )

    # This runs only one LLM call.
    result = str(run_crew_with_retry(crew))

    # This fallback dictionary prevents empty messages.
    parsed = {
        "PARTICIPANT_1": (
            "I would like to add that this point is very relevant to the topic.\n"
            "It shows how the issue affects people directly.\n"
            "In a real situation, this can influence decisions and outcomes.\n"
            "So this point should be considered seriously in the discussion."
        ),
        "PARTICIPANT_2": (
            "From a practical angle, implementation is very important.\n"
            "Any idea may sound good, but it must work in real life.\n"
            "Cost, time, skills, and public acceptance should be checked.\n"
            "Only then can we decide whether it is useful or not."
        ),
        "PARTICIPANT_3": (
            "I would like to present an opposing view here.\n"
            "There may be risks and limitations that we should not ignore.\n"
            "Sometimes the negative impact becomes visible only after implementation.\n"
            "So we should be careful before fully accepting this idea."
        ),
        "PARTICIPANT_4": (
            "Another practical point is the effect on normal people.\n"
            "For example, workplace changes can create both opportunities and pressure.\n"
            "Training and awareness are needed to handle this properly.\n"
            "Without planning, even a good idea can create problems."
        ),
        "PARTICIPANT_5": (
            "A balanced view is that both sides have valid points.\n"
            "The benefits can be useful, but the risks also need attention.\n"
            "We should not reject the idea completely or accept it blindly.\n"
            "The best approach is careful planning with human responsibility."
        )
    }

    # This stores current participant key while parsing multiline output.
    current_key = None

    # This stores temporary parsed values.
    temp_values = {
        "PARTICIPANT_1": [],
        "PARTICIPANT_2": [],
        "PARTICIPANT_3": [],
        "PARTICIPANT_4": [],
        "PARTICIPANT_5": [],
    }

    # This reads each line from LLM result.
    for line in result.splitlines():

        # This removes extra spaces.
        clean = line.strip()

        # This skips empty lines.
        if not clean:
            continue

        # This converts line to uppercase for label checking.
        upper_clean = clean.upper()

        # This detects Participant 1 label with colon on same line.
        if upper_clean.startswith("PARTICIPANT_1:"):
            current_key = "PARTICIPANT_1"
            first_value = clean.split(":", 1)[1].strip()
            if first_value:
                temp_values[current_key].append(first_value)
            continue

        # This detects Participant 1 label without message on same line.
        if upper_clean == "PARTICIPANT_1":
            current_key = "PARTICIPANT_1"
            continue

        # This detects Participant 2 label with colon on same line.
        if upper_clean.startswith("PARTICIPANT_2:"):
            current_key = "PARTICIPANT_2"
            first_value = clean.split(":", 1)[1].strip()
            if first_value:
                temp_values[current_key].append(first_value)
            continue

        # This detects Participant 2 label without message on same line.
        if upper_clean == "PARTICIPANT_2":
            current_key = "PARTICIPANT_2"
            continue

        # This detects Participant 3 label with colon on same line.
        if upper_clean.startswith("PARTICIPANT_3:"):
            current_key = "PARTICIPANT_3"
            first_value = clean.split(":", 1)[1].strip()
            if first_value:
                temp_values[current_key].append(first_value)
            continue

        # This detects Participant 3 label without message on same line.
        if upper_clean == "PARTICIPANT_3":
            current_key = "PARTICIPANT_3"
            continue

        # This detects Participant 4 label with colon on same line.
        if upper_clean.startswith("PARTICIPANT_4:"):
            current_key = "PARTICIPANT_4"
            first_value = clean.split(":", 1)[1].strip()
            if first_value:
                temp_values[current_key].append(first_value)
            continue

        # This detects Participant 4 label without message on same line.
        if upper_clean == "PARTICIPANT_4":
            current_key = "PARTICIPANT_4"
            continue

        # This detects Participant 5 label with colon on same line.
        if upper_clean.startswith("PARTICIPANT_5:"):
            current_key = "PARTICIPANT_5"
            first_value = clean.split(":", 1)[1].strip()
            if first_value:
                temp_values[current_key].append(first_value)
            continue

        # This detects Participant 5 label without message on same line.
        if upper_clean == "PARTICIPANT_5":
            current_key = "PARTICIPANT_5"
            continue

        # This adds normal line under current participant.
        if current_key:
            temp_values[current_key].append(clean)

    # This saves parsed multiline responses.
    for key, lines in temp_values.items():

        # This removes empty lines.
        clean_lines = [line for line in lines if line]

        # This updates parsed value if output exists.
        if clean_lines:
            parsed[key] = "\n".join(clean_lines)

    # This returns only participants to views.py.
    return {
        "stopped": False,
        "messages": [
            {
                "speaker": "Participant 1",
                "role": "participant1",
                "message": parsed["PARTICIPANT_1"]
            },
            {
                "speaker": "Participant 2",
                "role": "participant2",
                "message": parsed["PARTICIPANT_2"]
            },
            {
                "speaker": "Participant 3",
                "role": "participant3",
                "message": parsed["PARTICIPANT_3"]
            },
            {
                "speaker": "Participant 4",
                "role": "participant4",
                "message": parsed["PARTICIPANT_4"]
            },
            {
                "speaker": "Participant 5",
                "role": "participant5",
                "message": parsed["PARTICIPANT_5"]
            }
        ]
    }


def evaluate_discussion_score(topic, transcript, user_name="", side=""):
    """
    CHANGED:
    This function evaluates human user's GD performance.

    WHY:
    Counter response needs full conversation context.
    If user says "as Participant 3 said", evaluator should give counter marks.
    """

    # This creates LLM object.
    llm = get_llm()

    # This limits text to avoid token limit.
    transcript = transcript[-3000:]

    # This creates evaluator agent.
    evaluator = Agent(
        role="Discussion Evaluator",
        goal="Evaluate only the human user's real GD performance using full conversation context.",
        backstory="Strict GD evaluator who gives marks based on actual user performance and counter responses.",
        llm=llm,
        verbose=True
    )

    # This creates evaluation task.
    evaluation_task = Task(
        description=f"""
        Topic: {topic}
        User Name: {user_name}

        Full GD conversation:
        {transcript}

        Evaluate ONLY the human user named {user_name}.
        Do not score Moderator.
        Do not score Participant 1, Participant 2, Participant 3, Participant 4, or Participant 5.

        VERY IMPORTANT:
        - Do not give fixed average marks.
        - Do not give 50 or 60 by default.
        - Give marks only based on actual user performance.
        - Use full conversation to understand whether user replied to participants.
        - If user says "Participant 3 said", "as Participant 3 says", "I disagree", "but", "however", "I want to respond", or directly answers an opposing point, it is a counter response attempt.

        COUNTER RESPONSE RULE:
        - Give 0 only if user never responds to another participant.
        - If user directly replies to Participant 3 or any participant, give counter_response above 0.
        - If counter is weak or unclear but still attempts to respond, give 20-40.
        - If counter is understandable, give 40-70.
        - If counter is strong with logic/example, give 70-100.

        Scoring rules:

        RELEVANCE:
        - 0 if unrelated to topic
        - 30 if partly related
        - 60 if mostly relevant
        - 80+ if strongly focused on topic

        CLARITY:
        - 0 if unclear or random words
        - 40 if understandable but weak
        - 70 if clear
        - 90+ if very clear and confident

        ARGUMENT_STRENGTH:
        - 0 if no argument
        - 40 if basic point
        - 70 if good reasoning
        - 90+ if strong convincing argument

        LOGIC:
        - 0 if no logical flow
        - 40 if weak connection
        - 70 if logical
        - 90+ if very well structured

        EXAMPLES:
        - 0 if no example
        - 50 if one simple example
        - 80+ if strong real-world examples

        COMMUNICATION:
        - 0 if very poor or incomplete
        - 40 if basic communication
        - 70 if understandable
        - 90+ if confident and professional

        COUNTER_RESPONSE:
        - 0 if user never replied to any participant
        - 20-40 if user attempted counter but unclear
        - 40-70 if user responded to Participant 3 or another participant
        - 70-100 if user gave strong counter with logic/example

        OVERALL_PARTICIPATION:
        - 0 if no meaningful participation
        - 40 if very short/simple participation
        - 70 if active participation
        - 90+ if strong participation

        Output exactly:

        RELEVANCE: <0-100>
        CLARITY: <0-100>
        ARGUMENT_STRENGTH: <0-100>
        LOGIC: <0-100>
        EXAMPLES: <0-100>
        COMMUNICATION: <0-100>
        COUNTER_RESPONSE: <0-100>
        OVERALL_PARTICIPATION: <0-100>
        FINAL_SCORE: <average of above scores>
        REASON: <short reason based on user's actual performance>
        STRENGTHS: <one line>
        IMPROVEMENTS: <one line>
        """,
        expected_output="Performance-based scorecard out of 100.",
        agent=evaluator
    )

    # This creates Crew.
    crew = Crew(
        agents=[evaluator],
        tasks=[evaluation_task],
        process=Process.sequential,
        verbose=True
    )

    # This runs evaluator.
    result = str(run_crew_with_retry(crew)) if crew else ""

    # Default scores are 0, not fixed 50 or 60.
    scorecard = {
        "relevance": 0,
        "clarity": 0,
        "argument_strength": 0,
        "logic": 0,
        "examples": 0,
        "communication": 0,
        "counter_response": 0,
        "overall_participation": 0,
        "final_score": 0.0,
        "reason": "Score could not be evaluated properly.",
        "strengths": "No clear strengths identified.",
        "improvements": "Speak with more clarity, examples, structure, and counter responses."
    }

    # This maps output labels to dictionary keys.
    mapping = {
        "RELEVANCE": "relevance",
        "CLARITY": "clarity",
        "ARGUMENT_STRENGTH": "argument_strength",
        "LOGIC": "logic",
        "EXAMPLES": "examples",
        "COMMUNICATION": "communication",
        "COUNTER_RESPONSE": "counter_response",
        "OVERALL_PARTICIPATION": "overall_participation",
        "FINAL_SCORE": "final_score",
        "REASON": "reason",
        "STRENGTHS": "strengths",
        "IMPROVEMENTS": "improvements",
    }

    # This parses each output line.
    for line in result.splitlines():

        # This removes extra spaces.
        clean = line.strip()

        # This skips invalid lines.
        if ":" not in clean:
            continue

        # This splits key and value.
        key, value = clean.split(":", 1)

        # This cleans key.
        key = key.strip().upper()

        # This cleans value.
        value = value.strip()

        # This checks valid key.
        if key in mapping:

            # This gets field name.
            field = mapping[key]

            # This saves text fields.
            if field in ["reason", "strengths", "improvements"]:
                scorecard[field] = value

            # This saves numeric fields.
            else:
                try:
                    score_value = float(value)
                    scorecard[field] = max(0, min(100, score_value))
                except ValueError:
                    pass

    # This calculates final score if LLM missed final score.
    category_scores = [
        scorecard["relevance"],
        scorecard["clarity"],
        scorecard["argument_strength"],
        scorecard["logic"],
        scorecard["examples"],
        scorecard["communication"],
        scorecard["counter_response"],
        scorecard["overall_participation"],
    ]

    # This sets average if final_score is missing.
    if scorecard["final_score"] == 0 and any(score > 0 for score in category_scores):
        scorecard["final_score"] = round(sum(category_scores) / len(category_scores), 2)

    # This returns final scorecard.
    return scorecard