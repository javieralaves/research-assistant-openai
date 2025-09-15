import streamlit as st
import requests
import json

# Page configuration
st.set_page_config(
    page_title="Personal Research & Synthesis Assistant",
    page_icon="🔬",
    layout="wide"
)

# Title and instructions
st.title("🔬 Personal Research & Synthesis Assistant")
st.markdown("**Instructions:** Enter a topic and click submit to get a structured research summary with key findings, open questions, and action steps.")

# API endpoint configuration
API_BASE_URL = "http://localhost:8000"

# Input section
with st.container():
    st.subheader("📝 Research Query")
    
    # Topic input
    topic = st.text_input(
        "Topic to research:",
        placeholder="e.g., artificial intelligence in healthcare",
        help="Enter the topic you want to research and analyze"
    )
    
    # Create columns for toggles
    col1, col2 = st.columns(2)
    
    with col1:
        # Memory toggle
        use_memory = st.checkbox(
            "Use memory (retrieve related past research)",
            value=True,
            help="When enabled, the system will search for related past research to provide additional context"
        )
    
    with col2:
        # Search toggle
        use_search = st.checkbox(
            "Use web search (get live information)",
            value=True,
            help="When enabled, the system will search the web for current information about the topic"
        )
    
    # Submit button
    submit_button = st.button("🚀 Submit Research Query", type="primary")

# Results section
if submit_button and topic:
    with st.spinner("Analyzing topic and generating research summary..."):
        try:
            # Prepare API request
            payload = {
                "topic": topic,
                "use_memory": use_memory,
                "use_search": use_search
            }
            
            # Make API call
            response = requests.post(
                f"{API_BASE_URL}/research/summarize",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=60
            )
            
            # Check if request was successful
            if response.status_code == 200:
                result = response.json()
                
                if result.get("success", False):
                    data = result["data"]
                    
                    # Display results
                    st.success("✅ Research summary generated successfully!")
                    
                    # Summary section
                    st.subheader("📄 Summary")
                    st.write(data["summary"])
                    
                    # Create columns for structured lists
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        # Key findings
                        st.subheader("🔑 Key Findings")
                        for finding in data["key_findings"]:
                            st.write(f"• {finding}")
                        
                        # Open questions
                        st.subheader("❓ Open Questions")
                        for question in data["open_questions"]:
                            st.write(f"• {question}")
                    
                    with col2:
                        # Action steps
                        st.subheader("🎯 Action Steps")
                        for step in data["action_steps"]:
                            st.write(f"• {step}")
                    
                    # Memory context (if available)
                    if "memory_context" in data:
                        st.subheader("🧠 Retrieved Memory Context")
                        memory_ctx = data["memory_context"]
                        
                        if memory_ctx["retrieved_documents"] > 0:
                            st.info(f"Found {memory_ctx['retrieved_documents']} related research entries")
                            
                            # Display related topics with similarity scores
                            st.write("**Related past research:**")
                            for topic_name, score in zip(memory_ctx["related_topics"], memory_ctx["similarity_scores"]):
                                similarity_pct = score * 100
                                st.write(f"• {topic_name} (similarity: {similarity_pct:.1f}%)")
                        else:
                            st.info("No related past research found")
                    elif use_memory:
                        st.info("Memory was enabled but no related research was found")
                    
                    # Search sources (if available)
                    if "sources" in data and data["sources"]:
                        st.subheader("🌐 Web Search Sources")
                        st.info(f"Found {len(data['sources'])} web sources")
                        
                        # Display sources with links
                        for i, source in enumerate(data["sources"], 1):
                            with st.expander(f"📄 {i}. {source['title']}", expanded=False):
                                st.write(f"**Source:** {source['url']}")
                                st.write(f"**Excerpt:** {source['snippet']}")
                                if source['url']:
                                    st.markdown(f"[🔗 Open source]({source['url']})")
                    elif use_search:
                        st.info("Web search was enabled but no sources were found")
                    
                else:
                    # API returned success=false
                    error_msg = result.get("error", "Unknown error occurred")
                    st.error(f"❌ Research failed: {error_msg}")
                    
            else:
                # HTTP error
                st.error(f"❌ API request failed with status {response.status_code}")
                try:
                    error_data = response.json()
                    if "detail" in error_data:
                        st.write(f"**Error details:** {error_data['detail']}")
                except:
                    st.write(f"**Raw response:** {response.text}")
                    
        except requests.exceptions.ConnectionError:
            st.error("❌ Cannot connect to the research API. Make sure the FastAPI server is running on port 8000.")
            st.info("💡 Start the server with: `python main.py`")
            
        except requests.exceptions.Timeout:
            st.error("⏱️ Request timed out. The research query took too long to process.")
            
        except requests.exceptions.RequestException as e:
            st.error(f"❌ Network error: {str(e)}")
            
        except json.JSONDecodeError:
            st.error("❌ Invalid response format from API")
            
        except Exception as e:
            st.error(f"❌ Unexpected error: {str(e)}")

elif submit_button and not topic:
    st.warning("⚠️ Please enter a topic to research")

# Sidebar with information
with st.sidebar:
    st.subheader("ℹ️ About")
    st.write("""
    This research assistant uses AI to provide structured summaries of topics with:
    
    • **Summary**: Overview and significance
    • **Key Findings**: Important discoveries and insights  
    • **Open Questions**: Areas needing further research
    • **Action Steps**: Recommended next actions
    
    **Memory System**: When enabled, the assistant remembers past research and provides contextual insights.
    
    **Web Search**: When enabled, the assistant searches the web for live, current information about your topic.
    """)
    
    st.subheader("🔧 System Status")
    
    # Health check
    try:
        health_response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if health_response.status_code == 200:
            st.success("✅ API Server: Online")
        else:
            st.error("❌ API Server: Error")
    except:
        st.error("❌ API Server: Offline")
        st.caption("Start with: `python main.py`")
    
    st.subheader("📊 Usage Tips")
    st.write("""
    • Be specific with your topics for better results
    • Enable memory to build on past research
    • Enable web search for current information
    • Disable features for independent analysis
    • Use related topics to explore connections
    """)