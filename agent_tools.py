import duckdb
import networkx as nx
import chromadb
from chromadb.utils import embedding_functions
from pydantic import BaseModel, Field
from langchain_core.tools import tool

# Load embedding function once so ChromaDB queries match build_knowledge.py
_embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

class SQLQueryInput(BaseModel):
    query: str = Field(
        description=(
            "A strictly read-only SELECT SQL query targeting table gold.fact_wire_risk. "
            "Available columns: tx_id, sender_account_id, receiver_entity, amount, currency, "
            "timestamp, tx_ts, rolling_24h_vol, tx_count_24h, smurfing_flag, legal_name, "
            "jurisdiction, risk_rating, onboarding_date."
        )
    )

@tool(args_schema=SQLQueryInput)
def query_risk_warehouse(query: str) -> str:
    """Executes read-only analytical SQL queries against the Gold Risk Data Hub (DuckDB)."""
    clean_q = query.strip().upper()
    forbidden = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE", "CREATE"]
    if not clean_q.startswith("SELECT") or any(k in clean_q for k in forbidden):
        return "SECURITY VIOLATION: Only read-only SELECT statements are permitted."
    try:
        con = duckdb.connect("data/gold/risk_hub.duckdb", read_only=True)
        rows = con.execute(query).fetchall()
        cols = [desc[0] for desc in con.description]
        con.close()
        return f"Columns: {cols}\nRows: {rows}"
    except Exception as e:
        return f"SQL Execution Error: {str(e)}"

@tool
def trace_corporate_network(entity_id: str) -> str:
    """Traverses the Corporate Knowledge Graph up to 3 hops to uncover shell companies, subsidiaries, and sanctioned links."""
    kg = nx.read_gml("data/gold/corporate_risk_graph.gml")
    if entity_id not in kg:
        return f"Entity '{entity_id}' not found in the Knowledge Graph."
    paths = nx.single_source_shortest_path(kg, entity_id, cutoff=3)
    findings = []
    for target, path in paths.items():
        if target != entity_id:
            chain = " -> ".join(
                f"{path[i]} ({kg[path[i]][path[i+1]]['relation']})"
                for i in range(len(path) - 1)
            ) + f" -> {target}"
            findings.append(chain)
    return "\n".join(findings) if findings else "No outbound corporate relationships found."

@tool
def search_regulatory_policies(scenario_description: str) -> str:
    """Searches the compliance RAG vector store for matching AML, KYC, or Credit Risk policy clauses."""
    client = chromadb.PersistentClient(path="data/gold/risk_policy_vectordb")
    col = client.get_collection(
        name="aml_credit_policies",
        embedding_function=_embedding_fn
    )
    results = col.query(query_texts=[scenario_description], n_results=2)
    return "\n\n".join(results["documents"][0])
