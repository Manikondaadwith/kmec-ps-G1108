"""NeuroSentinel V4 Multi-Representation EEG Fusion Network."""
import math
import torch
import torch.nn as nn
import torch.nn.functional as F

class PositionalEncoding(nn.Module):
    def __init__(self, d_model, dropout=0.1, max_len=300):
        super().__init__()
        self.dropout = nn.Dropout(p=dropout)

        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(
            torch.arange(0, d_model, 2).float()
            * (-math.log(10000.0) / d_model)
        )
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        self.register_buffer("pe", pe.unsqueeze(0))

    def forward(self, x):
        x = x + self.pe[:, :x.size(1)]
        return self.dropout(x)


class EEGNetCNN(nn.Module):
    def __init__(
        self,
        n_channels=22,
        F1=64,
        D=4,
        dropout=0.4,
        embed_dim=64,
    ):
        super().__init__()
        F2 = F1 * D

        self.conv_temporal = nn.Conv2d(
            1, F1, (1, 64), padding="same", bias=False
        )
        self.bn1 = nn.BatchNorm2d(F1)
        self.conv_spatial = nn.Conv2d(
            F1, F2, (n_channels, 1), groups=F1, bias=False
        )
        self.bn2 = nn.BatchNorm2d(F2)
        self.elu1 = nn.ELU()
        self.pool1 = nn.AvgPool2d((1, 4))
        self.drop1 = nn.Dropout(dropout)

        self.conv_sep_dw = nn.Conv2d(
            F2, F2, (1, 16), padding="same", groups=F2, bias=False
        )
        self.conv_sep_pw = nn.Conv2d(F2, F2, (1, 1), bias=False)
        self.bn3 = nn.BatchNorm2d(F2)
        self.elu2 = nn.ELU()
        self.pool2 = nn.AvgPool2d((1, 4))
        self.drop2 = nn.Dropout(dropout)

        self.proj = nn.Linear(F2, embed_dim)

    def forward(self, x):
        x = x.unsqueeze(1)
        x = self.bn1(self.conv_temporal(x))
        x = self.conv_spatial(x)
        x = self.drop1(self.pool1(self.elu1(self.bn2(x))))
        x = self.conv_sep_pw(self.conv_sep_dw(x))
        x = self.drop2(self.pool2(self.elu2(self.bn3(x))))
        x = x.squeeze(2).permute(0, 2, 1)
        return self.proj(x)


class SpectrogramBranch(nn.Module):
    def __init__(
        self,
        n_channels=22,
        n_fft=128,
        hop_length=32,
        out_features=128,
        dropout=0.3,
    ):
        super().__init__()
        self.n_fft = n_fft
        self.hop_length = hop_length
        self.register_buffer("window", torch.hann_window(n_fft))

        self.cnn = nn.Sequential(
            nn.Conv2d(
                n_channels, 32, kernel_size=3, padding=1, bias=False
            ),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((4, 4)),
        )
        self.head = nn.Sequential(
            nn.Flatten(),
            nn.Linear(64 * 4 * 4, out_features),
            nn.ReLU(inplace=True),
            nn.Dropout(dropout),
        )

    def forward(self, x):
        B, C, T = x.shape
        xf = x.reshape(B * C, T).float()
        spec = torch.stft(
            xf,
            n_fft=self.n_fft,
            hop_length=self.hop_length,
            win_length=self.n_fft,
            window=self.window,
            center=False,
            return_complex=True,
        )
        power = torch.log1p(spec.abs().pow(2))
        F_bins, T_spec = power.shape[1], power.shape[2]
        power = power.reshape(B, C, F_bins, T_spec).to(x.dtype)
        return self.head(self.cnn(power))


class BandPowerBranch(nn.Module):
    BANDS = [
        (0.5, 4.0),
        (4.0, 8.0),
        (8.0, 13.0),
        (13.0, 30.0),
        (30.0, 40.0),
    ]

    def __init__(
        self,
        n_channels=22,
        fs=256,
        n_samples=1024,
        out_features=64,
        dropout=0.3,
    ):
        super().__init__()
        self.n_bands = len(self.BANDS)
        freqs = torch.fft.rfftfreq(n_samples, d=1.0 / fs)
        masks = [
            ((freqs >= lo) & (freqs < hi))
            for lo, hi in self.BANDS
        ]
        self.register_buffer("band_masks", torch.stack(masks))

        self.mlp = nn.Sequential(
            nn.Linear(n_channels * self.n_bands, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(inplace=True),
            nn.Dropout(dropout),
            nn.Linear(128, out_features),
            nn.ReLU(inplace=True),
            nn.Dropout(dropout),
        )

    def forward(self, x):
        X = torch.fft.rfft(x.float(), dim=-1)
        power = X.abs().pow(2)
        bp = [
            power[:, :, m].mean(dim=-1)
            for m in self.band_masks
        ]
        bp = torch.log1p(torch.stack(bp, dim=-1))
        bp = bp.reshape(x.shape[0], -1).to(x.dtype)
        return self.mlp(bp)


class MultiRepEEGModel(nn.Module):
    def __init__(
        self,
        n_classes=2,
        n_channels=22,
        fs=256,
        n_samples=1024,
        F1=64,
        D=4,
        cnn_dropout=0.4,
        nhead=4,
        num_layers=2,
        dim_feedforward=256,
        trans_dropout=0.2,
        embed_dim=64,
    ):
        super().__init__()

        self.raw_cnn = EEGNetCNN(
            n_channels, F1, D, cnn_dropout, embed_dim=embed_dim
        )
        self.d_model = embed_dim

        self.cls_token = nn.Parameter(torch.zeros(1, 1, embed_dim))
        nn.init.trunc_normal_(self.cls_token, std=0.02)

        self.pos_encoder = PositionalEncoding(
            embed_dim, trans_dropout, max_len=300
        )

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=embed_dim,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=trans_dropout,
            activation="gelu",
            batch_first=True,
        )
        self.transformer = nn.TransformerEncoder(
            encoder_layer, num_layers=num_layers
        )
        self.raw_norm = nn.LayerNorm(embed_dim)
        self.raw_drop = nn.Dropout(0.3)

        self.spec_branch = SpectrogramBranch(
            n_channels=n_channels,
            n_fft=128,
            hop_length=32,
            out_features=128,
            dropout=0.3,
        )
        self.band_branch = BandPowerBranch(
            n_channels=n_channels,
            fs=fs,
            n_samples=n_samples,
            out_features=64,
            dropout=0.3,
        )

        fused_dim = embed_dim + 128 + 64
        self.classifier = nn.Sequential(
            nn.Linear(fused_dim, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.3),
            nn.Linear(128, n_classes),
        )

    def forward(self, x):
        B = x.size(0)

        feat = self.raw_cnn(x)
        cls = self.cls_token.expand(B, -1, -1)
        feat = torch.cat([cls, feat], dim=1)
        feat = feat * math.sqrt(self.d_model)

        feat = self.pos_encoder(feat)
        out = self.transformer(feat)
        raw_feat = self.raw_drop(self.raw_norm(out[:, 0, :]))

        spec_feat = self.spec_branch(x)
        band_feat = self.band_branch(x)

        fused = torch.cat([raw_feat, spec_feat, band_feat], dim=1)
        return self.classifier(fused)


# The deployment consumes only the verified paper checkpoint.
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

MODEL_NAME = "NeuroSentinel V4 Multi-Representation EEG Fusion Network"
BUCKET_NAME = "ml-models"
MODEL_FILENAME = "epoch_006_checkpoint.pt"
MODEL_SHA256 = "e4c64e935446b5353f65eb736b3f0e5f19e3636e18c96a52481f8066d669cbda"
LOCAL_MODEL_PATH = f"/tmp/{MODEL_FILENAME}"


def verify_checkpoint(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != MODEL_SHA256:
        raise ValueError("Model checkpoint checksum does not match the selected epoch-6 artifact")


def download_model_if_needed():
    import requests
    target = Path(LOCAL_MODEL_PATH)
    if target.is_file():
        verify_checkpoint(target)
        return str(target)
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_KEY")
    if not url or not key:
        raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_KEY are required")
    headers = {"Authorization": f"Bearer {key}", "apikey": key}
    temp = None
    try:
        with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
            temp = Path(stream.name)
            with requests.get(f"{url}/storage/v1/object/{BUCKET_NAME}/{MODEL_FILENAME}", headers=headers, stream=True, timeout=300) as response:
                response.raise_for_status()
                for chunk in response.iter_content(chunk_size=8192):
                    stream.write(chunk)
        verify_checkpoint(temp)
        os.replace(temp, target)
        return str(target)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def load_verified_weights(path):
    # The full checkpoint contains optimizer and NumPy training state.
    # Unpickling is permitted only after checking its pinned SHA-256.
    verify_checkpoint(path)
    checkpoint = torch.load(path, map_location="cpu", weights_only=False)
    if checkpoint.get("completed_epoch") != 6:
        raise ValueError("Expected the selected epoch-6 checkpoint")
    return checkpoint["model_state_dict"]


def build_model():
    return MultiRepEEGModel()


def parameter_count(model):
    return sum(p.numel() for p in model.parameters() if p.requires_grad)
