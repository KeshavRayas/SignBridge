import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional

try:
    import torch_geometric.nn as pyg_nn
    from torch_geometric.utils import dense_to_sparse
    PYG_AVAILABLE = True
except ImportError:
    PYG_AVAILABLE = False


class HandGraph:
    @staticmethod
    def build_adjacency() -> torch.Tensor:
        connections = [
            (0,1), (1,2), (2,3), (3,4),
            (0,5), (5,6), (6,7), (7,8),
            (0,9), (9,10), (10,11), (11,12),
            (0,13), (13,14), (14,15), (15,16),
            (0,17), (17,18), (18,19), (19,20),
        ]
        adj = torch.zeros(21, 21)
        for i, j in connections:
            adj[i, j] = 1
            adj[j, i] = 1
        adj += torch.eye(21)
        return adj

    def __init__(self):
        self.adj_matrix = self.build_adjacency()
        if PYG_AVAILABLE:
            self.edge_index, _ = dense_to_sparse(self.adj_matrix)
        else:
            self.edge_index = None


class GraphAttentionBlock(nn.Module):
    def __init__(self, in_channels: int, out_channels: int, heads: int = 4, dropout: float = 0.1):
        super().__init__()
        self.in_channels = in_channels
        self.out_channels = out_channels
        self.heads = heads
        self.output_dim = out_channels * heads

        if PYG_AVAILABLE:
            self.layer = pyg_nn.GATConv(
                in_channels, out_channels, heads=heads, concat=True, dropout=dropout
            )
        else:
            self.W = nn.Linear(in_channels, self.output_dim, bias=False)
            self.dropout = nn.Dropout(dropout)
            self.relu = nn.ReLU()

    def forward(
        self,
        x: torch.Tensor,
        adj_matrix: Optional[torch.Tensor] = None,
        edge_index: Optional[torch.Tensor] = None,
        batch: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        if PYG_AVAILABLE:
            N, J, C = x.shape
            x_flat = x.reshape(N * J, C)
            if batch is None:
                batch = torch.arange(N, device=x.device).repeat_interleave(J)
            out = self.layer(x_flat, edge_index, batch)
            return out.reshape(N, J, self.output_dim)
        else:
            N, J, C = x.shape
            Wh = self.W(x)
            adj = adj_matrix.to(x.device)
            deg = adj.sum(dim=1)
            deg_inv_sqrt = deg.pow(-0.5)
            deg_inv_sqrt[deg_inv_sqrt == float('inf')] = 0
            D_inv_sqrt = torch.diag(deg_inv_sqrt).to(x.device)
            norm_adj = D_inv_sqrt @ adj @ D_inv_sqrt
            norm_adj_batch = norm_adj.unsqueeze(0).expand(N, -1, -1)
            out = torch.bmm(norm_adj_batch, Wh)
            out = self.relu(out)
            out = self.dropout(out)
            return out


class TemporalEncoder(nn.Module):
    def __init__(
        self,
        hidden_dim: int = 128,
        num_layers: int = 2,
        nhead: int = 4,
        dim_feedforward: int = 256,
        dropout: float = 0.1
    ):
        super().__init__()
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=hidden_dim,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            batch_first=True
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)
        self.positional_embedding = nn.Embedding(30, hidden_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        B, T, H = x.shape
        pos = torch.arange(T, device=x.device).long()
        pos_emb = self.positional_embedding(pos).unsqueeze(0)
        x = x + pos_emb
        return self.transformer(x)


class SignBridgeModel(nn.Module):
    def __init__(
        self,
        num_classes: int = 25,
        frames: int = 30,
        joints: int = 42,
        coords: int = 3,
        hidden_dim: int = 128,
        gat_heads: int = 4,
        gat_layers: int = 2,
        transformer_layers: int = 2,
        transformer_nhead: int = 4,
        dropout: float = 0.1
    ):
        super().__init__()
        self.hand_graph = HandGraph()
        self.hidden_dim = hidden_dim

        self.gat1 = GraphAttentionBlock(coords, hidden_dim // gat_heads, heads=gat_heads, dropout=dropout)
        self.gat2 = GraphAttentionBlock(hidden_dim, hidden_dim // gat_heads, heads=gat_heads, dropout=dropout)

        self.temporal_encoder = TemporalEncoder(
            hidden_dim=hidden_dim,
            num_layers=transformer_layers,
            nhead=transformer_nhead,
            dim_feedforward=hidden_dim * 2,
            dropout=dropout
        )

        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, num_classes)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        B, T, J, C = x.shape
        x = x.reshape(B * T, J, C)

        if PYG_AVAILABLE:
            edge_index = self.hand_graph.edge_index.to(x.device)
            batch = torch.arange(B * T, device=x.device).repeat_interleave(J)
            x = self.gat1(x, edge_index=edge_index, batch=batch)
            x = self.gat2(x, edge_index=edge_index, batch=batch)
        else:
            adj_matrix = self.hand_graph.adj_matrix.to(x.device)
            x = self.gat1(x, adj_matrix=adj_matrix)
            x = self.gat2(x, adj_matrix=adj_matrix)

        x = x.mean(dim=1)
        x = x.reshape(B, T, self.hidden_dim)
        x = self.temporal_encoder(x)
        x = x.mean(dim=1)
        return self.classifier(x)

    def count_parameters(self) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad)
