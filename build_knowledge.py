import networkx as nx
import chromadb
from chromadb.utils import embedding_functions

# --- A. Build Knowledge Graph ---
risk_kg = nx.DiGraph()
risk_kg.add_edge("ACC_8821", "Apex_Trading_LLC", relation="TRANSFERRED_FUNDS_TO", weight=38100)
risk_kg.add_edge("Apex_Trading_LLC", "Horizon_Holdings_BVI", relation="SUBSIDIARY_OF", share=85)
risk_kg.add_edge("Horizon_Holdings_BVI", "Sanctioned_Entity_Z", relation="DIRECTOR_INTERLOCK", share=0)
risk_kg.add_edge("ACC_4410", "Global_Logistics_Inc", relation="TRANSFERRED_FUNDS_TO", weight=45000)
nx.write_gml(risk_kg, "data/gold/corporate_risk_graph.gml")
print("Knowledge Graph saved with", risk_kg.number_of_nodes(), "nodes.")

# --- B. Build Vector RAG Store ---
ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
chroma_client = chromadb.PersistentClient(path="data/gold/risk_policy_vectordb")

try:
    chroma_client.delete_collection("aml_credit_policies")
except Exception:
    pass

policy_collection = chroma_client.create_collection(
    name="aml_credit_policies",
    embedding_function=ef
)

policy_collection.add(
    documents=[
        "POLICY AML-104 (Structuring & Sanctions Exposure): Any account exhibiting smurfing patterns (multiple sub-$10,000 transfers totaling >$10,000 within 24 hours) that is connected within 3 hops in the corporate registry to an offshore holding company or sanctioned entity requires an immediate Suspicious Activity Report (SAR) filing and account freeze recommendation.",
        "POLICY CR-209 (Single Counterparty Concentration): Corporate accounts transferring >$100,000 to a single unrated counterparty within 7 days require an enhanced credit review.",
        "POLICY KYC-301 (Standard Wire Clearance): Routine transfers below $10,000 with no velocity anomalies or adverse graph links require no manual intervention."
    ],
    metadatas=[{"code": "AML-104"}, {"code": "CR-209"}, {"code": "KYC-301"}],
    ids=["id_aml_104", "id_cr_209", "id_kyc_301"]
)
print("Vector RAG policy index built successfully.")
