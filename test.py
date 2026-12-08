
from chatbot import get_response
from decision_engine import (
    identify_decision_type,
    update_preferences,
    check_information_sufficiency,
    generate_follow_up_question,
    generate_recommendation,
    process_decision
)

# Test decision classification
test_messages = [
    "Should I learn Python or Java for internships?",
    "Which certification should I pursue?",
    "Should I choose AI or web development?",
    "I don't know what career to pursue after engineering."
]

print("===== DECISION ENGINE TEST =====")

for message in test_messages:
    print("\nStudent:", message)
    print("Result:", identify_decision_type(message))


preferences = {}

preferences = update_preferences(
    preferences,
    "I want to get a software internship."
)

print("\nPreferences after message 1:", preferences)

preferences = update_preferences(
    preferences,
    "I'm comfortable with Java."
)

print("\nPreferences after message 2:", preferences)

# Use consistent test data for recommendation testing
decision_type = "Programming language selection"

preferences = {
    "goal": "get a software development internship",
    "existing_skills": ["Java"],
    "experience_level": "beginner"
}


# Test information sufficiency
print("\n===== INFORMATION SUFFICIENCY TEST =====")

decision_type = "Programming language selection"

result = check_information_sufficiency(
    decision_type,
    "Choosing whether to learn another programming language for a software development internship.",
    preferences
)

print("Decision type:", decision_type)
print("Preferences:", preferences)
print("Sufficiency result:", result)


# Test recommendation generation
print("\n===== RECOMMENDATION TEST =====")

recommendation = generate_recommendation(
    decision_type,
    "Choosing which programming language to learn for a software development internship.",
    preferences
)

print("\nReasoning:", recommendation["reasoning"])

print("\nRanked options:")

for option, score in recommendation["ranked_options"]:
    print(f"{option}: {score}/10")

decision_state = {
    "decision_type": None,
    "preferences": {},
    "sufficiency_result": None,
    "awaiting_confirmation": False,
    "confirmed": False
}

print("\n===== INTEGRATED DECISION TEST =====")

decision_state = process_decision(
    "I want a software development internship. "
    "I know Java and I'm a beginner. "
    "Should I learn another programming language?",
    decision_state
)

print("\nDecision state:", decision_state)


# Test confirmation
decision_state = process_decision(
    "Yes, that's correct.",
    decision_state,
    confirmed=True
)

print("\n===== CONFIRMATION TEST =====")
print("\nUpdated decision state:", decision_state)

print("\n===== CORRECTION TEST =====")

correction_state = {
    "decision_type": "Skill Acquisition Decision",
    "description": "Deciding whether to learn another language for an internship.",
    "preferences": {
        "internship_type": "software development",
        "known_languages": ["Java"]
    },
    "sufficiency_result": None,
    "awaiting_confirmation": True,
    "confirmed": False,
    "status": "awaiting_confirmation"
}

correction_state = process_decision(
    "No, I actually want to decide which programming language to learn from scratch.",
    correction_state,
    correction=True
)

print("\nCorrected decision state:", correction_state)

print("\n===== FOLLOW-UP QUESTION TEST =====")

question = generate_follow_up_question(
    "Internship selection",
    "Choosing a suitable internship opportunity.",
    {
        "goal": "get an internship",
        "experience_level": "beginner"
    },
    ["preferred technical domain"]
)

print("\nCampusCompanion:", question)


print("\n===== INSUFFICIENT INFORMATION TEST =====")

incomplete_state = {
    "decision_type": None,
    "description": None,
    "preferences": {},
    "sufficiency_result": None,
    "awaiting_confirmation": False,
    "confirmed": False
}

incomplete_state = process_decision(
    "I want to get an internship.",
    incomplete_state
)

print("\nUpdated decision state:", incomplete_state)
print("\nFollow-up question:", incomplete_state.get("follow_up_question"))

print("\n===== FOLLOW-UP RESPONSE TEST =====")

incomplete_state = process_decision(
    "I'm interested in software development.",
    incomplete_state
)

print("\nUpdated decision state:", incomplete_state)

# Existing chatbot conversation test
print("\n===== CHATBOT TEST =====")

messages = []

while True:
    user_input = input("You: ")

    if user_input.lower() == "exit":
        break

    messages.append({
        "role": "user",
        "content": user_input
    })

    response = get_response(messages)

    print("CampusCompanion:", response)

    messages.append({
        "role": "assistant",
        "content": response
    })




