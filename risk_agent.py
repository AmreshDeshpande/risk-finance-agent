import os
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver
from langchain_google_genai import ChatGoogleGenerativeAI
from agent_tools import (
    query_risk_warehouse,
    trace_corporate_network,
    search_regulatory_policies,
)

if not os.environ.get("GOOGLE_API_KEY"):
    raise ValueError("Please set GOOGLE_API_KEY first: export GOOGLE_API_KEY='your-key'")

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]

tools = [query_risk_warehouse, trace_corporate_network, search_regulatory_policies]
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite").bind_tools(tools)

def investigator_node(state: AgentState):
    system_msg = (
        "You are an Autonomous BFSI Financial Crime & Risk Investigator. "
        "Follow this strict investigation protocol:\n"
        "1. Query the Gold Risk Warehouse (gold.fact_wire_risk) for structured transaction anomalies.\n"
        "2. Trace connected entities in the Corporate Knowledge Graph up to 3 hops.\n"
        "3. Retrieve exact internal compliance policy codes from the RAG store.\n"
        "4. Synthesize an audit-ready Risk Assessment citing exact figures, graph paths, and policy codes."
    )
    response = llm.invoke([{"role": "system", "content": system_msg}] + state["messages"])
    return {"messages": [response]}

def human_approval_gate(state: AgentState):
    print("\n[EXECUTING FINAL ACTION]: SAR Filing & Account Freeze Dispatched to Compliance Queue.")
    return state

# Build Cyclic StateGraph
workflow = StateGraph(AgentState)
workflow.add_node("investigator", investigator_node)
workflow.add_node("tools", ToolNode(tools))
workflow.add_node("human_approval_gate", human_approval_gate)

workflow.add_edge(START, "investigator")
workflow.add_conditional_edges(
    "investigator",
    tools_condition,
    {"tools": "tools", END: "human_approval_gate"},
)
workflow.add_edge("tools", "investigator")
workflow.add_edge("human_approval_gate", END)

memory = MemorySaver()
app = workflow.compile(checkpointer=memory, interrupt_before=["human_approval_gate"])

def extract_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            block.get("text", "") for block in content if isinstance(block, dict) and "text" in block
        )
    return str(content)

if __name__ == "__main__":
    config = {"configurable": {"thread_id": "investigation_ACC_8821"}}
    query = (
        "Investigate account ACC_8821 for suspicious wire activity, "
        "hidden beneficial ownership links, and applicable AML policies."
    )

    print("=== STARTING AUTONOMOUS INVESTIGATION ===")
    for event in app.stream({"messages": [("user", query)]}, config=config):
        for node, values in event.items():
            # Skip LangGraph's internal __interrupt__ tuple event
            if node == "__interrupt__" or not isinstance(values, dict):
                continue
            msg = values["messages"][-1]
            print(f"\n--- Node: {node} ---")
            text_out = extract_text(msg.content)
            if text_out.strip():
                print(text_out)
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    print(f"Calling Tool: {tc['name']} | Args: {tc['args']}")

    snapshot = app.get_state(config)
    if snapshot.next == ("human_approval_gate",):
        print("\n==========================================")
        print("AGENT PAUSED AT HUMAN-IN-THE-LOOP GATE")
        decision = input("Approve SAR filing & escalation? (yes/no): ").strip().lower()
        if decision == "yes":
            for _ in app.stream(None, config=config):
                pass
        else:
            print("Escalation rejected by analyst. Case closed without filing.")
