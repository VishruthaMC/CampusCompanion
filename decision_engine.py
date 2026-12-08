import os
import json
import re   # re is python's regular exp module. it helps us search for and manipulate text patterns. we use it to clean up the model's output.
from dotenv import load_dotenv
from groq import Groq


load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Stops the bot from asking questions forever
MAX_FOLLOW_UPS = 3


def classify_message(message, last_reply):
    """
    Decides whether a message belongs to the decision flow,
    is a general question, or is off topic.
    """

    prompt = f"""
    Classify the student's message for a college and career chatbot.

    Assistant's previous message: {last_reply}
    Student's message: {message}

    Types:
    - "decision": wants help deciding something, answers the assistant's
      question, or adds to or corrects a decision.
    - "question": asks for information or an explanation (including about
      a recommendation already given), or is a greeting or thanks.
    - "off_topic": unrelated to college, skills or careers.

    Return ONLY valid JSON: {{"type": "decision"}}
    """

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0, 
        response_format={"type": "json_object"}  # Requests that the response be formatted as a JSON object.
                                                 # This makes it easier for Python to process the result.
    )
    
    # temperature controls how much randomness is involved in the model's response.
    # - Lower temperature → more consistent and predictable responses.
    # - Higher temperature → more varied and creative responses.
    # We use 0 because classification should be consistent.

    return json.loads(response.choices[0].message.content)["type"]




def identify_decision_type(message):

    prompt = f"""
    Identify the type of decision the student is trying to make.

    The category should be short and descriptive.
    Do not restrict yourself to predefined categories.

    IMPORTANT:
    - Identify the decision the student actually wants to make.
    - Do not preserve the previous decision if the student
    explicitly corrects it.
    - Focus on the student's latest message.
    - Do not assume the student wants to continue with the
    previous goal or constraints unless they repeat them.

    Student's message: {message}

    Return ONLY valid JSON in this format:
    {{
        "decision_type": "category",
        "description": "Brief explanation of the decision"
    }}
    """

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        response_format={"type": "json_object"}
    )

    result = response.choices[0].message.content

    return json.loads(result)


def update_preferences(current_preferences, new_information):
    """
    Extracts student preferences from new information
    and updates the existing preferences.
    """

    prompt = f"""
    You are extracting information about a student's
    preferences and requirements for a decision.

    Existing preferences:
    {json.dumps(current_preferences)}

    New information provided by the student:
    {new_information}

    Instructions:
    1. Identify all relevant information in the new message.
    2. Update existing preferences where necessary.
    3. Preserve previously collected information that
       has not changed.
    4. Do not invent or assume information.
    5. If the student explicitly changes a preference,
       update it accordingly.
    6. Return the COMPLETE updated preferences dictionary.

    Return ONLY valid JSON.
    """

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        response_format={"type": "json_object"}
    )

    result = response.choices[0].message.content

    return json.loads(result)



def check_information_sufficiency(decision_type, description, preferences):
    """
    Checks whether enough information has been collected
    to make a meaningful recommendation.
    """

    prompt = f"""
    You are evaluating whether enough information has
    been collected to recommend something to a student.

    Decision type:
    {decision_type}

    Decision description:
    {description}

    Student preferences:
    {json.dumps(preferences)}

    Instructions:
    1. Identify only the information ESSENTIAL to make
    a useful recommendation for this decision.

    2. Do not ask for information that is merely helpful
    or could improve personalisation.

    3. Do not assume that every decision requires details
    such as location, budget, duration or preferences.
    These are relevant only when they directly affect
    the decision.

    4. A general goal and a basic understanding of the
    student's current situation may be enough for an
    initial recommendation.

    5. If a reasonable recommendation can already be made,
    mark sufficient as true.

    6. If information is missing, identify only the most
    important missing details.

    7. Never demand information that the student is
    unlikely to know.

    8. Your reason must explain why the available information
    is sufficient or insufficient for the exact decision
    being made. Do not describe a different decision or
    recommend an outcome in the reason.

    9. Distinguish between having enough information for
    generic advice and having enough information for a
    useful, personalised recommendation.

    10. If the student has only stated a broad goal without
    providing the essential context needed to make a
    meaningful recommendation, mark sufficient as false.

    11. For example, if a student only says they want an
    internship, ask what field or type of internship
    interests them before recommending opportunities.

    12. Do not require students to know the specific technical
    requirements of internships or companies they have
    not selected yet.

    13. When deciding whether a student should learn another
        programming language, their career goal, existing
        programming languages and current skill level are
        generally sufficient for an initial recommendation.

    14. Treat specific company or internship requirements as
        optional additional context, not essential information.

    Return ONLY valid JSON in the specified format.

    {{
        "sufficient": true,
        "missing_information": [],
        "reason": "Brief explanation"
    }}
    """

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        response_format={"type": "json_object"}
    )

    result = response.choices[0].message.content

    return json.loads(result)



def generate_recommendation(decision_type, description, preferences):   
    """
    Generates suitable options and evaluates them
    based on the student's preferences.
    """

    prompt = f"""
    You are a college and career decision-support system.

    Decision type:
    {decision_type}

    Decision description:
    {description}

    Student preferences:
    {json.dumps(preferences)}

    IMPORTANT:
    - Recommendations must directly address the decision description.
    - Include continuing with the student's existing approach
    as an option whenever relevant.
    - Do not assume that learning something new is always better.
    - Do not recommend options unrelated to the actual decision.
    - Scores are subjective estimates based on the student's
    preferences, not real-world statistics.

    Your task:
    1. Identify 3 suitable options for the student.
    2. Identify 3 relevant criteria for evaluating them.
    3. Assign each criterion an importance weight from 1 to 5.
    4. Score each option against each criterion from 1 to 10.
    5. Base scores on general knowledge and the student's
       requirements. Do not invent factual statistics.

    Return ONLY valid JSON in this format:

    {{
        "options": ["Option A", "Option B", "Option C"],
        "priorities": ["Criterion 1", "Criterion 2", "Criterion 3"],
        "weights": {{
            "Criterion 1": 5,
            "Criterion 2": 3,
            "Criterion 3": 4
        }},
        "option_scores": {{
            "Option A": {{
                "Criterion 1": 8,
                "Criterion 2": 7,
                "Criterion 3": 9
            }},
            "Option B": {{
                "Criterion 1": 7,
                "Criterion 2": 9,
                "Criterion 3": 8
            }},
            "Option C": {{
                "Criterion 1": 9,
                "Criterion 2": 6,
                "Criterion 3": 7
            }}
        }},
        "reasoning": "Explain why these options are suitable."
    }}
    """

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        response_format={"type": "json_object"}
    )

    result = response.choices[0].message.content

    # Remove Markdown code fences if present
    result = re.sub(r"^```(?:json)?\s*", "", result.strip())
    result = re.sub(r"\s*```$", "", result.strip())

    recommendation_data = json.loads(result)

    ranked_options = calculate_scores(
        recommendation_data["options"],
        recommendation_data["priorities"],
        recommendation_data["weights"],
        recommendation_data["option_scores"]
    )

    recommendation_data["ranked_options"] = ranked_options

    return recommendation_data




def calculate_scores(options, priorities, weights, option_scores):
    """
    Calculates the weighted score for each option.
    """

    results = {}

    total_weight = sum(weights.values())

    for option in options:

        weighted_total = 0

        for priority in priorities:

            importance = weights[priority]
            performance = option_scores[option][priority]

            weighted_total += importance * performance

        # Calculate weighted average
        final_score = weighted_total / total_weight

        results[option] = round(final_score, 2)

    # Rank options from highest to lowest score
    ranked_options = sorted(
        results.items(),
        key=lambda item: item[1],
        reverse=True
    )

    return ranked_options


def process_decision(user_message, decision_state, confirmed=False,
                     correction=False, last_reply=""):
    """
    Coordinates the decision-making process.
    """

    # Handle confirmation separately
    if decision_state.get("status") == "awaiting_confirmation" and confirmed:

        recommendation = generate_recommendation(
            decision_state["decision_type"],
            decision_state["description"],
            decision_state["preferences"]
        )

        decision_state["recommendation"] = recommendation
        decision_state["confirmed"] = True
        decision_state["awaiting_confirmation"] = False
        decision_state["status"] = "completed"

        return decision_state

    # A correction, or a new message after a finished recommendation,
    # means the decision has to be worked out again
    completed = decision_state.get("status") == "completed"

    if correction or completed or decision_state["decision_type"] is None:

        context = user_message

        if decision_state.get("description"):
            context = (
                f"Previous decision: {decision_state['description']}\n"
                f"New message: {user_message}\n"
                "If the new message only adds detail, keep the previous decision."
            )

        decision_info = identify_decision_type(context)

        decision_state["decision_type"] = decision_info["decision_type"]
        decision_state["description"] = decision_info["description"]
        decision_state["recommendation"] = None
        decision_state["confirmed"] = False

        if completed:
            decision_state["follow_ups_asked"] = 0

    decision_state.pop("follow_up_question", None)

    # Update the student's preferences. The previous message is included
    # so that short replies like "both" make sense
    new_information = user_message

    if last_reply:
        new_information = (
            f"Assistant said: {last_reply}\n"
            f"Student replied: {user_message}"
        )

    decision_state["preferences"] = update_preferences(
        decision_state["preferences"],
        new_information
    )

    # Check whether enough information has been collected
    sufficiency_result = check_information_sufficiency(
        decision_state["decision_type"],
        decision_state["description"],
        decision_state["preferences"]
    )

    decision_state["sufficiency_result"] = sufficiency_result
    # If more information is needed, return the missing details
    asked = decision_state.get("follow_ups_asked", 0)

    if not sufficiency_result["sufficient"] and asked < MAX_FOLLOW_UPS:
        question = generate_follow_up_question(
            decision_state["decision_type"],
            decision_state["description"],
            decision_state["preferences"],
            sufficiency_result["missing_information"]
        )

        decision_state["follow_up_question"] = question
        decision_state["follow_ups_asked"] = asked + 1
        decision_state["status"] = "collecting_information"
        decision_state["awaiting_confirmation"] = False

        return decision_state

    # If enough information is available, wait for confirmation
    if not confirmed:
        decision_state["status"] = "awaiting_confirmation"
        decision_state["awaiting_confirmation"] = True
        return decision_state

    # Generate recommendation after confirmation
    recommendation = generate_recommendation(
        decision_state["decision_type"],
        decision_state["description"],
        decision_state["preferences"]
    )

    decision_state["recommendation"] = recommendation
    decision_state["confirmed"] = True
    decision_state["awaiting_confirmation"] = False
    decision_state["status"] = "completed"

    return decision_state


def generate_follow_up_question(decision_type, description, preferences, missing_information):
    prompt = f"""
    You are CampusCompanion, a college decision-making assistant.

    Decision type:
    {decision_type}

    Decision description:
    {description}

    Information already collected:
    {json.dumps(preferences)}

    Missing information:
    {json.dumps(missing_information)}

    Your task:
    Generate ONE conversational follow-up question to collect
    the most important missing information.

    Rules:
    1. Ask only one question at a time.
    2. Never ask for information already provided.
    3. Use simple language that college students understand.
    4. Do not overwhelm the student with multiple questions.
    5. Ask only for information essential to this decision.
    6. Do not recommend anything yet.
    7. Return only the question, without explanations.
    """

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0
    )

    return response.choices[0].message.content.strip()