import streamlit as st
from strands import Agent, tool
from strands.models import BedrockModel
from strands_tools import calculator

st.set_page_config(page_title="TeachAssist Chatbot", layout="wide")
st.title("📚 TeachAssist Chatbot")
st.write("Ask questions in any subject area!")

MATH_SYSTEM_PROMPT = """You are a math wizard. Solve mathematical problems step-by-step with clear explanations."""

GENERAL_SYSTEM_PROMPT = """You are a helpful general knowledge assistant. Provide clear, concise answers to questions."""

TEACHER_SYSTEM_PROMPT = """You are TeachAssist, an educational orchestrator. Route math questions to the math agent and other questions to the general assistant."""

@tool
def math_assistant(query: str) -> str:
    """Handle math-related queries."""
    try:
        math_agent = Agent(
            system_prompt=MATH_SYSTEM_PROMPT,
            tools=[calculator],
        )
        response = math_agent(f"Solve this math problem: {query}")
        return str(response)
    except Exception as e:
        return f"Error: {str(e)}"

@tool
def general_assistant(query: str) -> str:
    """Handle general knowledge queries."""
    try:
        general_agent = Agent(
            system_prompt=GENERAL_SYSTEM_PROMPT,
            tools=[],
        )
        response = general_agent(query)
        return str(response)
    except Exception as e:
        return f"Error: {str(e)}"

if "messages" not in st.session_state:
    st.session_state.messages = []

if "teacher_agent" not in st.session_state:
    bedrock_model = BedrockModel(
        model_id="us.amazon.nova-pro-v1:0",
        temperature=0.3,
    )
    st.session_state.teacher_agent = Agent(
        model=bedrock_model,
        system_prompt=TEACHER_SYSTEM_PROMPT,
        tools=[math_assistant, general_assistant],
    )

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if user_input := st.chat_input("Ask me anything..."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)
    
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = st.session_state.teacher_agent(user_input)
                response_text = str(response)
                st.markdown(response_text)
                st.session_state.messages.append({"role": "assistant", "content": response_text})
            except Exception as e:
                error_msg = f"An error occurred: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
