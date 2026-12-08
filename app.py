# import streamlit as st
# from chatbot import get_response
# from decision_engine import process_decision

# # Configure the webpage
# st.set_page_config(
#     page_title="CampusCompanion",
#     page_icon="🎓",
#     layout="centered"
# )

# # Display the chatbot title
# st.title("🎓 CampusCompanion")
# st.write("Your interactive college decision-making assistant.")

# # Initialize decision state
# if "decision_state" not in st.session_state:
#     st.session_state.decision_state = {
#         "decision_type": None,
#         "description": None,
#         "preferences": {},
#         "sufficiency_result": None,
#         "awaiting_confirmation": False,
#         "confirmed": False,
#         "status": "new"
#     }

# # Initialize chat history
# if "messages" not in st.session_state:
#     st.session_state.messages = [
#         {
#             "role": "assistant",
#             "content": "Hey! I'm CampusCompanion. 👋 I can help you make college-related decisions. What are you trying to decide today?"
#         }
#     ]

# # Display previous messages
# for message in st.session_state.messages:
#     with st.chat_message(message["role"]):
#         st.write(message["content"])

# # Accept user input
# user_input = st.chat_input("Type your message here...")

# if user_input:

#     # Save the user's message
#     st.session_state.messages.append({
#         "role": "user",
#         "content": user_input
#     })

#     # Generate the AI response
#     with st.chat_message("user"):
#         st.write(user_input)

#     with st.chat_message("assistant"):
#         with st.spinner("Thinking..."):
#             try:
#                 current_state = st.session_state.decision_state

#                 # Handle confirmation or correction
#                 if current_state["status"] == "awaiting_confirmation":

#                     if user_input.lower().strip() in ["yes", "yes, that's correct", "correct"]:
#                         decision_state = process_decision(
#                             user_input,
#                             current_state,
#                             confirmed=True
#                         )

#                     elif user_input.lower().strip() in ["no", "no, that's wrong"]:
#                         decision_state = process_decision(
#                             user_input,
#                             current_state,
#                             correction=True
#                         )

#                     else:
#                         decision_state = process_decision(
#                             user_input,
#                             current_state,
#                             correction=True
#                         )

#                 else:
#                     decision_state = process_decision(
#                         user_input,
#                         current_state
#                     )

#                 st.session_state.decision_state = decision_state
                
#                 # Generate the assistant's response based on the decision status

#                 if decision_state["status"] == "collecting_information":
#                     response = decision_state["follow_up_question"]

#                 elif decision_state["status"] == "awaiting_confirmation":
#                     response = (
#                         f"I understand that you're trying to decide: "
#                         f"{decision_state['description']}\n\n"
#                         "Is that correct? Reply **yes** to continue or **no** to correct me."
#                     )

#                 elif decision_state["status"] == "completed":
#                     recommendation = decision_state["recommendation"]

#                     response = recommendation["reasoning"] + "\n\n**Options considered:**\n"

#                     for option, score in recommendation["ranked_options"]:
#                         response += f"- {option}: {score}/10\n"
#                 st.write(response)

#                 # Save the chatbot's response
#                 st.session_state.messages.append({
#                     "role": "assistant",
#                     "content": response
#                 })

#             except Exception as e:
#                 st.error(f"Something went wrong: {e}")




import copy
import streamlit as st
from chatbot import get_response
from decision_engine import process_decision, classify_message

# Configure the webpage
st.set_page_config(
    page_title="CampusCompanion",
    page_icon="🎓",
    layout="centered"
)

# Display the chatbot title
st.title("🎓 CampusCompanion")
st.write("Your interactive college decision-making assistant.")

# Initialize decision state
if "decision_state" not in st.session_state:
    st.session_state.decision_state = {
        "decision_type": None,
        "description": None,
        "preferences": {},
        "sufficiency_result": None,
        "awaiting_confirmation": False,
        "confirmed": False,
        "status": "new"
    }

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Hey! I'm CampusCompanion. 👋 I can help you make college-related decisions. What are you trying to decide today?"
        }
    ]

# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

# Accept user input
user_input = st.chat_input("Type your message here...")

if user_input:

    # Save the user's message
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    # Generate the AI response
    with st.chat_message("user"):
        st.write(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                # Work on a copy so a failed API call can't half-update the state
                current_state = copy.deepcopy(st.session_state.decision_state)
                decision_state = current_state
                response = None

                # Ignore capitals and punctuation, so "Yes." and "yes" both work
                answer = "".join(
                    c for c in user_input.lower() if c.isalpha() or c == " "
                ).strip()
                awaiting = current_state["status"] == "awaiting_confirmation"

                if awaiting and answer in [
                    "yes", "y", "yeah", "yep", "ok", "okay", "sure", "correct",
                    "yes thats correct", "thats correct", "yes correct"
                ]:
                    decision_state = process_decision(
                        user_input, current_state, confirmed=True
                    )

                elif awaiting and answer in ["no", "n", "nope", "no thats wrong", "thats wrong"]:
                    response = "No problem. What did I get wrong?"

                else:
                    last_reply = st.session_state.messages[-2]["content"]
                    message_type = classify_message(user_input, last_reply)

                    if message_type == "question":
                        response = get_response(st.session_state.messages)

                    elif message_type == "off_topic":
                        response = (
                            "I can only help with college topics like placements, "
                            "internships, skills and careers."
                        )

                    else:
                        decision_state = process_decision(
                            user_input,
                            current_state,
                            correction=awaiting,
                            last_reply=last_reply
                        )

                st.session_state.decision_state = decision_state

                # Generate the assistant's response based on the decision status
                if response is None:

                    if decision_state["status"] == "collecting_information":
                        response = decision_state["follow_up_question"]

                    elif decision_state["status"] == "awaiting_confirmation":
                        response = (
                            f"I understand that you're trying to decide: "
                            f"{decision_state['description']}\n\n"
                            "Is that correct? Reply **yes** to continue or tell me what to change."
                        )

                    elif decision_state["status"] == "completed":
                        recommendation = decision_state["recommendation"]
                        best = recommendation["ranked_options"][0][0]

                        response = (
                            f"**Top choice: {best}**\n\n"
                            + recommendation["reasoning"]
                            + "\n\n**Options considered:**\n"
                        )

                        for option, score in recommendation["ranked_options"]:
                            response += f"- {option}: {score}/10\n"

                st.write(response)

                # Save the chatbot's response
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response
                })

            except Exception as e:
                st.error(f"Something went wrong: {e}")
