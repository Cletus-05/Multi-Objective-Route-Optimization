
import os, sys
sys.path.insert(0, os.path.dirname(__file__))

from app.services.graph_builder import GraphBuilder
from app.services.gnn_model import GNNEdgeWeightModel

print("Loading Kochi OSM + GTFS graph...")
builder = GraphBuilder()
G = builder.build()
print(f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

print("Training GNN on real edge features...")
gnn = GNNEdgeWeightModel(input_dim=7, hidden_dim=64, output_dim=1)
gnn.initialize_weights(G)
gnn.fine_tune(G, epochs=50, lr=1e-3)

print("Saving trained weights...")
import torch, pathlib
pathlib.Path("data/models").mkdir(parents=True, exist_ok=True)
if gnn.model:
    torch.save(gnn.model.state_dict(), "data/models/gnn_kochi.pt")
    print("Saved → data/models/gnn_kochi.pt")

print("Done! Restart the backend server to use trained weights.")