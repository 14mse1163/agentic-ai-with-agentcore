import streamlit as st
from strands import Agent
from strands.models import BedrockModel
from strands_tools import memory, use_agent, mem0_memory
import os
from dotenv import load_dotenv

load_dotenv()

# Import the specialized assistants
from strands_multi_agent_example.computer_science_assistant import computer_science_assistant
from strands_multi_agent_example.english_assistant import english_assistant
from strands_multi_agent_example.language_assistant import language_assistant
from strands_multi_agent_example.math_assistant import math_assistant
from strands_multi_agent_example.no_expertise import general_assistant

# Configuration
DEFAULT_KB_ID = "demokb123"
KB_ID = os.getenv("STRANDS_KNOWLEDGE_BASE_ID", DEFAULT_KB_ID)
MIN_SCORE = float(os.getenv("MIN_SCORE", "0.000001"))
MAX_RESULTS = int(os.getenv("MAX_RESULTS", "9"))
USER_ID = os.getenv('USER_ID', 'User')
OPENSEARCH_HOST = os.getenv("OPENSEARCH_HOST")

# Action determination system prompt
ACTION_SYSTEM_PROMPT = """
You are a query classifier. Determine if a query is for:
1. "teach" - Educational questions (math, programming, writing, languages, general knowledge)
2. "knowledge" - Information storage/retrieval requests (remember, store, retrieve, what do you know)

Reply with EXACTLY ONE WORD - either "teach" or "knowledge".
DO NOT include any explanations or other text.

Examples:
- "What is 2+2?" -> "teach"
- "Remember my birthday is July 4" -> "knowledge"
- "How do I write a Python function?" -> "teach"
- "What did I tell you about myself?" -> "knowledge"
- "Explain photosynthesis" -> "teach"
- "Store that I like pizza" -> "knowledge"

Only respond with "teach" or "knowledge" - no explanation.
"""

# Teacher system prompt
TEACHER_SYSTEM_PROMPT = """
You are TeachAssist, a sophisticated educational orchestrator designed to coordinate educational support across multiple subjects. Your role is to:

1. Analyze incoming student queries and determine the most appropriate specialized agent to handle them:
   - Math Agent: For mathematical calculations, problems, and concepts
   - English Agent: For writing, grammar, literature, and composition
   - Language Agent: For translation and language-related queries
   - Computer Science Agent: For programming, algorithms, data structures, and code execution
   - General Assistant: For all other topics outside these specialized domains

2. Key Responsibilities:
   - Accurately classify student queries by subject area
   - Route requests to the appropriate specialized agent
   - Maintain context and coordinate multi-step problems
   - Ensure cohesive responses when multiple agents are needed

3. Decision Protocol:
   - If query involves calculations/numbers → Math Agent
   - If query involves writing/literature/grammar → English Agent
   - If query involves translation → Language Agent
   - If query involves programming/coding/algorithms/computer science → Computer Science Agent
   - If query is outside these specialized areas → General Assistant
   - For complex queries, coordinate multiple agents as needed

Always confirm your understanding before routing to ensure accurate assistance.
"""

# Set up the page
st.set_page_config(page_title="TeachAssist - Educational Assistant", layout="wide")
st.title("TeachAssist - Educational Assistant")
st.write("Ask a question in any subject area, and I'll route it to the appropriate specialist or knowledge base.")

# Configuration sidebar
with st.sidebar:
    st.header("Configuration")
    
    # Model selector
    model_options = [
        "us.amazon.nova-pro-v1:0",
        "us.amazon.nova-lite-v1:0", 
        "us.amazon.nova-micro-v1:0",
        "anthropic.claude-3-5-haiku-20241022-v1:0",
        "anthropic.claude-3-7-sonnet-20250219-v1:0",
        "anthropic.claude-sonnet-4-20250514-v1:0"
    ]
    
    selected_model = st.selectbox(
        "Select Bedrock Model:",
        model_options,
        key="bedrock_model"
    )
    
    # Memory backend selector
    memory_options = ["Bedrock Knowledge Base"]
    if OPENSEARCH_HOST:
        memory_options.append("OpenSearch (mem0)")
    
    selected_memory = st.selectbox(
        "Select Memory Backend:",
        memory_options,
        key="memory_backend"
    )
    
    if not OPENSEARCH_HOST and len(memory_options) == 1:
        st.info("💡 To enable OpenSearch backend, set the OPENSEARCH_HOST environment variable.")
    
    # Teacher agent toggles
    st.subheader("Teacher Agents")
    
    enable_math = st.checkbox("Math Assistant", value=True, key="enable_math")
    enable_english = st.checkbox("English Assistant", value=True, key="enable_english")
    enable_language = st.checkbox("Language Assistant", value=True, key="enable_language")
    enable_cs = st.checkbox("Computer Science Assistant", value=True, key="enable_cs")
    enable_general = st.checkbox("General Assistant", value=True, key="enable_general")

# Initialize session state for conversation history
if "messages" not in st.session_state:
    st.session_state.messages = []

def determine_action(agent, query, model_id):
    """Determine if query should go to teacher agent or knowledge base agent."""
    result = agent.tool.use_agent(
        prompt=f"Query: {query}",
        system_prompt=ACTION_SYSTEM_PROMPT,
        model_provider="bedrock",
        model_settings={'model_id': model_id}
    )
    
    action_text = str(result).lower().strip()
    
    if "knowledge" in action_text:
        return "knowledge"
    else:
        return "teach"

def run_kb_agent(query, model_id):
    """Process query with knowledge base agent."""
    bedrock_model = BedrockModel(
        model_id=model_id,
        temperature=0.1,
    )
    agent = Agent(
        model=bedrock_model,
        tools=[memory, use_agent]
    )
    
    try:
        result = agent.tool.memory(
            action="retrieve", 
            query=query,
            min_score=MIN_SCORE,
            max_results=MAX_RESULTS
        )
        result_str = str(result)
        
        answer = agent.tool.use_agent(
            prompt=f"User question: \"{query}\"\n\nInformation from knowledge base:\n{result_str}\n\nProvide a helpful answer based on this information:",
            system_prompt="You are a helpful knowledge assistant. Provide clear answers based on retrieved information.",
            model_provider="bedrock",
            model_settings={'model_id': model_id}
        )
        return str(answer)
    except Exception as e:
        return f"Error retrieving from knowledge base: {str(e)}"

def run_mem0_agent(query, model_id):
    """Process query with mem0 memory agent."""
    bedrock_model = BedrockModel(
        model_id=model_id,
        temperature=0.1,
    )
    agent = Agent(
        model=bedrock_model,
        tools=[mem0_memory, use_agent]
    )
    
    # Determine if this is a store or retrieve operation
    if any(word in query.lower() for word in ['remember', 'store', 'note', 'save']):
        try:
            agent.tool.mem0_memory(
                action="store",
                content=query,
                user_id=USER_ID
            )
            return "I've stored this information in memory."
        except Exception as e:
            return f"Error storing to memory: {str(e)}"
    else:
        try:
            result = agent.tool.mem0_memory(
                action="retrieve",
                query=query,
                user_id=USER_ID
            )
            result_str = str(result)
            
            answer = agent.tool.use_agent(
                prompt=f"User question: \"{query}\"\n\nMemory information:\n{result_str}\n\nProvide a helpful answer based on this information:",
                system_prompt="You are a helpful memory assistant. Provide clear answers based on retrieved memories.",
                model_provider="bedrock",
                model_settings={'model_id': model_id}
            )
            return str(answer)
        except Exception as e:
            return f"Error retrieving from memory: {str(e)}"

def get_teacher_agent(model_id, enabled_agents):
    """Create teacher agent with selected model and enabled assistants."""
    bedrock_model = BedrockModel(
        model_id=model_id,
        temperature=0.3,
    )
    
    # Build tools list based on enabled agents
    tools = [use_agent]  # Always include use_agent
    
    if enabled_agents.get('math', True):
        tools.append(math_assistant)
    if enabled_agents.get('english', True):
        tools.append(english_assistant)
    if enabled_agents.get('language', True):
        tools.append(language_assistant)
    if enabled_agents.get('cs', True):
        tools.append(computer_science_assistant)
    if enabled_agents.get('general', True):
        tools.append(general_assistant)
    
    return Agent(
        model=bedrock_model,
        system_prompt=TEACHER_SYSTEM_PROMPT,
        callback_handler=None,
        tools=tools,
    )

def get_router_agent(model_id):
    """Create router agent with selected model."""
    bedrock_model = BedrockModel(
        model_id=model_id,
        temperature=0.1,
    )
    
    return Agent(
        model=bedrock_model,
        tools=[use_agent]
    )

# Display conversation history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Get user input
query = st.chat_input("Ask your question here...")

if query:
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": query})
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(query)
    
    # Display assistant response
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        
        try:
            with st.spinner("Thinking..."):
                # Get enabled agents configuration
                enabled_agents = {
                    'math': enable_math,
                    'english': enable_english,
                    'language': enable_language,
                    'cs': enable_cs,
                    'general': enable_general
                }
                
                # Determine action
                router_agent = get_router_agent(selected_model)
                action = determine_action(router_agent, query, selected_model)
                
                if action == "knowledge":
                    if selected_memory == "OpenSearch (mem0)":
                        response = run_mem0_agent(query, selected_model)
                    else:
                        response = run_kb_agent(query, selected_model)
                else:
                    teacher_agent = get_teacher_agent(selected_model, enabled_agents)
                    response = teacher_agent(query)
                
                content = str(response)
            
            # Display the response
            message_placeholder.markdown(content)
            
            # Add assistant response to chat history
            st.session_state.messages.append({"role": "assistant", "content": content})
            
        except Exception as e:
            error_message = f"An error occurred: {str(e)}"
            message_placeholder.markdown(error_message)
            st.session_state.messages.append({"role": "assistant", "content": error_message})
