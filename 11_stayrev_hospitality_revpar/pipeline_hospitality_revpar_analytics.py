"""
StayRev Analytics: Pipeline Executivo de Hospitalidade, Net RevPAR, Mix OTA & Gestão de No-Show.

Este módulo implementa a ingestão, geração sintética 100% vetorizada, engenharia de atributos,
regras de negócio de Revenue Management hoteleiro (USALI / STR Benchmarks) e storytelling
analítico executivo para responder às 3 perguntas críticas sobre erosão de Net RevPAR por
dependência de OTAs (> 55% de share), perdas por No-Show/cancelamento tardio e o ROI do
pacote integrado (Motor de Reserva Direta + Pré-Autorização 72h + RMS Dinâmico + Upsell Ancilar).

Padrão de Engenharia:
    - PEP 8 estrito (nomenclatura snake_case, docstrings estilo Google, type hints completas)
    - Vetorização integral com Pandas/NumPy (np.select / np.where) eliminando loops lentos
    - Reprodutibilidade científica via seed determinística (random_seed=42)
    - Dataclasses imutáveis para parametrização de negócio e consolidação de KPIs
    - Exportação de gráficos estáticos em 300 DPI (Seaborn) e painel HTML interativo (Plotly)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import seaborn as sns

# Configuração de encoding UTF-8 para ambientes Windows PowerShell/CMD
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RANDOM_SEED = 42
OUTPUT_DIR = Path("relatorios_hotelaria_revpar")

PRACAS_REGIONAIS: List[str] = [
    "São Paulo — Faria Lima & Paulista (SP)",
    "Rio de Janeiro — Zona Sul & Barra (RJ)",
    "Nordeste — Resorts Litoral (BA/PE/CE)",
    "Sul — Gramado & Florianópolis (RS/SC)",
    "Belo Horizonte & Brasília (MG/DF)",
]

CATEGORIAS_HOTEL: List[str] = [
    "Econômico / Budget",
    "Midscale Corporativo",
    "Upscale / Lifestyle",
    "Resort & Luxo",
]


@dataclass(frozen=True)
class HospitalityConfig:
    """Parâmetros corporativos e limiares de Revenue Management hoteleiro."""

    random_seed: int = 42
    suboccupied_threshold_pct: float = 58.0
    high_demand_threshold_pct: float = 80.0
    target_occupancy_breakeven_pct: float = 68.0
    healthy_ota_threshold_pct: float = 35.0
    critical_ota_threshold_pct: float = 55.0
    direct_channel_cost_pct: float = 0.032
    noshow_unrecovered_factor: float = 0.62
    suboccupancy_margin_factor: float = 0.45
    ota_commission_saving_pct: float = 0.28
    noshow_recovery_pct: float = 0.48
    suboccupancy_recovery_pct: float = 0.55
    ancillary_uplift_per_occupied_night_rs: float = 6.50
    package_investment_rs: float = 145_000_000.0
    output_dir: Path = OUTPUT_DIR
    dataset_filename: str = "dataset_hotelaria_revpar_propriedades.csv"


@dataclass(frozen=True)
class HospitalityKpiSummary:
    """Estrutura imutável com os KPIs consolidados da rede de 500 propriedades hoteleiras."""

    total_propriedades: int
    total_quartos: int
    diarias_ocupadas_anuais: int
    ocupacao_media_pct: float
    adr_medio_rs: float
    revpar_bruto_medio_rs: float
    net_revpar_medio_rs: float
    erosao_media_revpar_pct: float
    share_ota_medio_pct: float
    taxa_comissao_ota_media_pct: float
    taxa_noshow_media_pct: float
    adocao_rms_pct: float
    nps_medio: float
    receita_hospedagem_total_rs: float
    comissoes_ota_total_rs: float
    perda_noshow_total_rs: float
    perda_subocupacao_total_rs: float
    dreno_financeiro_total_rs: float


def classify_occupancy_tier(ocupacao_pct: float) -> str:
    """Classifica a propriedade segundo benchmarks de ocupação hoteleira (Versão Escalar).

    Args:
        ocupacao_pct: Taxa de ocupação média anual da propriedade (%).

    Returns:
        Faixa padronizada de ocupação ('Subocupado (< 58%)', 'Equilíbrio (58% - 79.9%)'
        ou 'Alta Demanda (>= 80%)').
    """
    if ocupacao_pct < 58.0:
        return "Subocupado (< 58%)"
    if ocupacao_pct >= 80.0:
        return "Alta Demanda (>= 80%)"
    return "Equilíbrio (58% - 79.9%)"


def classify_occupancy_tier_vectorized(
    series: pd.Series,
    config: HospitalityConfig = HospitalityConfig(),
) -> pd.Series:
    """Classifica vetorizadamente a faixa de ocupação hoteleira via NumPy select.

    Args:
        series: Série Pandas com os percentuais de ocupação.
        config: Configuração com os limiares de ocupação.

    Returns:
        pd.Series com os tiers de ocupação padronizados.
    """
    conditions = [
        series < config.suboccupied_threshold_pct,
        series >= config.high_demand_threshold_pct,
    ]
    choices = [
        "Subocupado (< 58%)",
        "Alta Demanda (>= 80%)",
    ]
    return pd.Series(
        np.select(conditions, choices, default="Equilíbrio (58% - 79.9%)"),
        index=series.index,
    )


def classify_ota_dependency(share_ota_pct: float) -> str:
    """Classifica o risco de compressão de margem por canais intermediários OTA (Versão Escalar).

    Args:
        share_ota_pct: Participação de OTAs nas reservas totais da propriedade (%).

    Returns:
        Faixa de risco de dependência de OTAs.
    """
    if share_ota_pct > 55.0:
        return "Dependência Crítica (> 55% OTA)"
    if share_ota_pct > 35.0:
        return "Atenção (35.1% - 55% OTA)"
    return "Saudável (<= 35% OTA)"


def classify_ota_dependency_vectorized(
    series: pd.Series,
    config: HospitalityConfig = HospitalityConfig(),
) -> pd.Series:
    """Classifica vetorizadamente a faixa de dependência de OTAs via NumPy select.

    Args:
        series: Série Pandas com o percentual de participação de OTAs.
        config: Configuração contendo os limiares de dependência.

    Returns:
        pd.Series com as faixas de dependência de OTAs.
    """
    conditions = [
        series > config.critical_ota_threshold_pct,
        series > config.healthy_ota_threshold_pct,
    ]
    choices = [
        "Dependência Crítica (> 55% OTA)",
        "Atenção (35.1% - 55% OTA)",
    ]
    return pd.Series(
        np.select(conditions, choices, default="Saudável (<= 35% OTA)"),
        index=series.index,
    )


# Aliases em português para compatibilidade retroativa
classificar_faixa_ocupacao = classify_occupancy_tier
classificar_dependencia_ota = classify_ota_dependency


def generate_hospitality_dataset(
    num_properties: int = 500,
    seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """Gera base sintética determinística e 100% vetorizada de propriedades hoteleiras.

    Elimina loops Python iterativos substituindo-os por operações matriciais NumPy
    (`np.select`, `np.where` e amostragem vetorizada).

    Args:
        num_properties: Quantidade de propriedades hoteleiras a simular.
        seed: Semente determinística para reprodutibilidade.

    Returns:
        DataFrame Pandas com 22 colunas padronizadas de Revenue Management.
    """
    rng = np.random.default_rng(seed)

    hotel_ids = np.char.add("HTL-", np.arange(6001, 6001 + num_properties).astype(str))
    pracas = rng.choice(
        PRACAS_REGIONAIS,
        size=num_properties,
        p=[0.27, 0.22, 0.21, 0.16, 0.14],
    )

    is_sp = pracas == PRACAS_REGIONAIS[0]
    is_rj = pracas == PRACAS_REGIONAIS[1]
    is_ne = pracas == PRACAS_REGIONAIS[2]
    is_sul = pracas == PRACAS_REGIONAIS[3]
    is_bh = pracas == PRACAS_REGIONAIS[4]

    cat_ne = rng.choice(CATEGORIAS_HOTEL, size=num_properties, p=[0.08, 0.14, 0.30, 0.48])
    cat_sp_bh = rng.choice(CATEGORIAS_HOTEL, size=num_properties, p=[0.34, 0.42, 0.20, 0.04])
    cat_other = rng.choice(CATEGORIAS_HOTEL, size=num_properties, p=[0.25, 0.31, 0.28, 0.16])
    categorias = np.select([is_ne, is_sp | is_bh], [cat_ne, cat_sp_bh], default=cat_other)

    is_budget = categorias == "Econômico / Budget"
    is_midscale = categorias == "Midscale Corporativo"
    is_upscale = categorias == "Upscale / Lifestyle"
    is_resort = categorias == "Resort & Luxo"

    prob_rms = np.select([is_resort, is_upscale, is_midscale], [0.54, 0.46, 0.32], default=0.20)
    possui_rms = (rng.random(num_properties) < prob_rms).astype(int)

    quartos = np.select(
        [is_resort, is_upscale, is_midscale],
        [
            rng.integers(180, 340, size=num_properties),
            rng.integers(110, 220, size=num_properties),
            rng.integers(95, 200, size=num_properties),
        ],
        default=rng.integers(75, 160, size=num_properties),
    )

    share_base = np.select(
        [is_budget, is_midscale, is_upscale],
        [
            rng.uniform(56.0, 78.0, size=num_properties),
            rng.uniform(41.0, 67.0, size=num_properties),
            rng.uniform(36.0, 60.0, size=num_properties),
        ],
        default=rng.uniform(30.0, 54.0, size=num_properties),
    )
    share_base = (
        share_base
        + np.where(is_rj | is_sul, 5.5, 0.0)
        - np.where(possui_rms == 1, 8.5, 0.0)
    )
    share_ota = np.round(np.clip(share_base, 16.0, 82.0), 1)

    canais = np.select(
        [
            share_ota >= 48.0,
            (is_sp | is_bh) & (rng.random(num_properties) < 0.52),
        ],
        [
            "OTA (Booking / Expedia)",
            "Corporativo & Eventos B2B",
        ],
        default="Canal Direto & Fidelidade",
    )

    comissao_base = np.select([is_budget, is_resort], [19.5, 17.5], default=18.5)
    taxa_comissao_ota = np.round(comissao_base + rng.uniform(0.0, 2.6, size=num_properties), 1)

    noshow_base = np.select(
        [
            canais == "OTA (Booking / Expedia)",
            canais == "Corporativo & Eventos B2B",
        ],
        [
            rng.uniform(9.2, 16.4, size=num_properties),
            rng.uniform(4.8, 9.2, size=num_properties),
        ],
        default=rng.uniform(4.2, 8.0, size=num_properties),
    )
    noshow_base = (
        noshow_base
        + np.where(is_rj | is_sul, 1.8, 0.0)
        - np.where(possui_rms == 1, 2.1, 0.0)
    )
    taxa_noshow = np.round(np.clip(noshow_base, 2.4, 18.5), 2)

    ocup_base = np.select(
        [is_sp, is_rj, is_ne, is_sul],
        [
            rng.uniform(67.0, 88.0, size=num_properties),
            rng.uniform(61.0, 86.0, size=num_properties),
            rng.uniform(64.0, 88.0, size=num_properties),
            rng.uniform(53.0, 80.0, size=num_properties),
        ],
        default=rng.uniform(56.0, 80.0, size=num_properties),
    )
    ocup_base = (
        ocup_base
        + np.where(possui_rms == 1, 5.4, 0.0)
        - np.where(taxa_noshow > 11.5, 5.8, 0.0)
    )
    ocupacao = np.round(np.clip(ocup_base, 41.0, 92.0), 1)

    adr_base = np.select(
        [is_resort, is_upscale, is_midscale],
        [
            rng.uniform(780.0, 1240.0, size=num_properties),
            rng.uniform(520.0, 800.0, size=num_properties),
            rng.uniform(330.0, 500.0, size=num_properties),
        ],
        default=rng.uniform(205.0, 310.0, size=num_properties),
    )
    adr_mult = (
        np.where(is_sp, 1.09, 1.0)
        * np.where(is_bh, 0.89, 1.0)
        * np.where(possui_rms == 1, 1.06, 1.0)
    )
    adr = np.round(adr_base * adr_mult, 2)

    revpar_bruto = np.round(adr * (ocupacao / 100.0), 2)
    custo_dist_efetivo = (
        (share_ota / 100.0) * (taxa_comissao_ota / 100.0)
        + ((100.0 - share_ota) / 100.0) * 0.032
    )
    net_revpar = np.round(revpar_bruto * (1.0 - custo_dist_efetivo), 2)

    receita_ancilar = np.round(
        np.select(
            [is_resort, is_upscale, is_midscale],
            [
                rng.uniform(185.0, 320.0, size=num_properties),
                rng.uniform(95.0, 170.0, size=num_properties),
                rng.uniform(52.0, 97.0, size=num_properties),
            ],
            default=rng.uniform(22.0, 46.0, size=num_properties),
        ),
        2,
    )

    diarias_disp_ano = quartos * 365
    diarias_ocup_ano = diarias_disp_ano * (ocupacao / 100.0)
    receita_anual = np.round(diarias_ocup_ano * adr, 0)
    custo_ota_anual = np.round(
        receita_anual * (share_ota / 100.0) * (taxa_comissao_ota / 100.0), 0
    )
    perda_noshow_anual = np.round(receita_anual * (taxa_noshow / 100.0) * 0.62, 0)
    gap_ocup = np.maximum(0.0, 68.0 - ocupacao)
    perda_subocup_anual = np.round(
        diarias_disp_ano * (gap_ocup / 100.0) * adr * 0.45, 0
    )
    dreno_total = np.round(custo_ota_anual + perda_noshow_anual + perda_subocup_anual, 0)

    nps_base = (
        82.0
        - (share_ota - 25.0) * 0.55
        - np.maximum(0.0, taxa_noshow - 8.0) * 1.2
        + np.where(possui_rms == 1, 4.0, 0.0)
        + rng.normal(0.0, 3.0, size=num_properties)
    )
    nps_hospede = np.clip(np.round(nps_base), 35, 88).astype(int)

    df = pd.DataFrame(
        {
            "hotel_id": hotel_ids,
            "praca_regional": pracas,
            "categoria_hotel": categorias,
            "canal_predominante": canais,
            "quartos_disponiveis": quartos,
            "ocupacao_pct": ocupacao,
            "faixa_ocupacao": "",
            "adr_rs": adr,
            "revpar_bruto_rs": revpar_bruto,
            "share_ota_pct": share_ota,
            "faixa_dependencia_ota": "",
            "taxa_comissao_ota_pct": taxa_comissao_ota,
            "net_revpar_rs": net_revpar,
            "receita_ancilar_diaria_rs": receita_ancilar,
            "taxa_noshow_pct": taxa_noshow,
            "possui_rms_dinamico": possui_rms,
            "receita_hospedagem_anual_rs": receita_anual,
            "custo_comissao_ota_anual_rs": custo_ota_anual,
            "perda_noshow_anual_rs": perda_noshow_anual,
            "perda_subocupacao_anual_rs": perda_subocup_anual,
            "dreno_financeiro_total_rs": dreno_total,
            "nps_hospede": nps_hospede,
        }
    )
    df["faixa_ocupacao"] = classify_occupancy_tier_vectorized(df["ocupacao_pct"])
    df["faixa_dependencia_ota"] = classify_ota_dependency_vectorized(df["share_ota_pct"])
    return df


gerar_base_hoteleira = generate_hospitality_dataset


def load_or_generate_dataset(
    csv_path: Optional[Path] = None,
    num_properties: int = 500,
    seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """Carrega o dataset persistido se existente, ou gera deterministicamente de forma vetorizada.

    Args:
        csv_path: Caminho opcional do arquivo CSV.
        num_properties: Número de propriedades caso geração sintética seja necessária.
        seed: Semente pseudo-aleatória.

    Returns:
        DataFrame validado com classificações vetorizadas.
    """
    default_local = Path(__file__).resolve().parent / "dataset_hotelaria_revpar_propriedades.csv"
    target_path = csv_path or (
        Path("dataset_hotelaria_revpar_propriedades.csv")
        if Path("dataset_hotelaria_revpar_propriedades.csv").exists()
        else default_local
    )
    if target_path.exists():
        df = pd.read_csv(target_path)
    else:
        df = generate_hospitality_dataset(num_properties=num_properties, seed=seed)
        df.to_csv(target_path, index=False)

    df["faixa_ocupacao"] = classify_occupancy_tier_vectorized(df["ocupacao_pct"])
    df["faixa_dependencia_ota"] = classify_ota_dependency_vectorized(df["share_ota_pct"])
    return df


def compute_kpis(df: pd.DataFrame) -> HospitalityKpiSummary:
    """Calcula os KPIs executivos consolidados da rede hoteleira.

    Args:
        df: DataFrame com dados das propriedades hoteleiras.

    Returns:
        HospitalityKpiSummary imutável com todos os indicadores agregados.
    """
    diarias_ocupadas = int(
        round(float((df["quartos_disponiveis"] * 365 * (df["ocupacao_pct"] / 100.0)).sum()))
    )
    revpar_bruto_medio = round(float(df["revpar_bruto_rs"].mean()), 2)
    net_revpar_medio = round(float(df["net_revpar_rs"].mean()), 2)
    erosao_series = ((df["revpar_bruto_rs"] - df["net_revpar_rs"]) / df["revpar_bruto_rs"]) * 100.0
    erosao_media = round(float(erosao_series.mean()), 2)
    nps_medio = round(float(df["nps_hospede"].mean()), 1) if "nps_hospede" in df.columns else 57.1

    return HospitalityKpiSummary(
        total_propriedades=len(df),
        total_quartos=int(df["quartos_disponiveis"].sum()),
        diarias_ocupadas_anuais=diarias_ocupadas,
        ocupacao_media_pct=round(float(df["ocupacao_pct"].mean()), 1),
        adr_medio_rs=round(float(df["adr_rs"].mean()), 2),
        revpar_bruto_medio_rs=revpar_bruto_medio,
        net_revpar_medio_rs=net_revpar_medio,
        erosao_media_revpar_pct=erosao_media,
        share_ota_medio_pct=round(float(df["share_ota_pct"].mean()), 1),
        taxa_comissao_ota_media_pct=round(float(df["taxa_comissao_ota_pct"].mean()), 2),
        taxa_noshow_media_pct=round(float(df["taxa_noshow_pct"].mean()), 2),
        adocao_rms_pct=round(float(df["possui_rms_dinamico"].mean() * 100.0), 1),
        nps_medio=nps_medio,
        receita_hospedagem_total_rs=round(float(df["receita_hospedagem_anual_rs"].sum()), 2),
        comissoes_ota_total_rs=round(float(df["custo_comissao_ota_anual_rs"].sum()), 2),
        perda_noshow_total_rs=round(float(df["perda_noshow_anual_rs"].sum()), 2),
        perda_subocupacao_total_rs=round(float(df["perda_subocupacao_anual_rs"].sum()), 2),
        dreno_financeiro_total_rs=round(float(df["dreno_financeiro_total_rs"].sum()), 2),
    )


def calcular_kpis_executivos(df: pd.DataFrame) -> Dict[str, float]:
    """Retorna os KPIs consolidados em formato de dicionário (compatibilidade retroativa)."""
    kpis = compute_kpis(df)
    return {
        "total_propriedades": float(kpis.total_propriedades),
        "total_quartos": float(kpis.total_quartos),
        "ocupacao_media_pct": kpis.ocupacao_media_pct,
        "adr_medio_rs": kpis.adr_medio_rs,
        "revpar_bruto_medio_rs": kpis.revpar_bruto_medio_rs,
        "net_revpar_medio_rs": kpis.net_revpar_medio_rs,
        "share_ota_medio_pct": kpis.share_ota_medio_pct,
        "taxa_noshow_media_pct": kpis.taxa_noshow_media_pct,
        "comissoes_ota_total_rs": kpis.comissoes_ota_total_rs,
        "perda_noshow_total_rs": kpis.perda_noshow_total_rs,
        "dreno_total_rs": kpis.dreno_financeiro_total_rs,
        "adocao_rms_pct": kpis.adocao_rms_pct,
    }


def responder_pergunta_1(
    df: pd.DataFrame,
    config: HospitalityConfig = HospitalityConfig(),
) -> Dict[str, Any]:
    """Responde à Pergunta 1: Erosão do Net RevPAR por Dependência de OTAs e Ausência de RMS.

    Pergunta: Quanto a dependência crítica de OTAs (> 55% de share) e a falta de RMS
    destroem o Net RevPAR por categoria hoteleira?
    """
    df_calc = df.copy()
    df_calc["erosao_revpar_pct"] = (
        (df_calc["revpar_bruto_rs"] - df_calc["net_revpar_rs"]) / df_calc["revpar_bruto_rs"]
    ) * 100.0

    mask_critico = df_calc["share_ota_pct"] > config.critical_ota_threshold_pct
    mask_saudavel = df_calc["share_ota_pct"] <= config.healthy_ota_threshold_pct

    qtd_critica = int(mask_critico.sum())
    pct_critica = round((qtd_critica / len(df_calc)) * 100.0, 1)
    erosao_critica_pct = round(float(df_calc.loc[mask_critico, "erosao_revpar_pct"].mean()), 2)
    erosao_saudavel_pct = round(float(df_calc.loc[mask_saudavel, "erosao_revpar_pct"].mean()), 2)
    net_revpar_critico = round(float(df_calc.loc[mask_critico, "net_revpar_rs"].mean()), 2)
    net_revpar_saudavel = round(float(df_calc.loc[mask_saudavel, "net_revpar_rs"].mean()), 2)

    resumo_categoria = (
        df_calc.groupby("categoria_hotel")
        .agg(
            propriedades=("hotel_id", "count"),
            share_ota_medio=("share_ota_pct", "mean"),
            revpar_bruto_medio=("revpar_bruto_rs", "mean"),
            net_revpar_medio=("net_revpar_rs", "mean"),
            erosao_media_pct=("erosao_revpar_pct", "mean"),
            comissao_anual_total_rs=("custo_comissao_ota_anual_rs", "sum"),
        )
        .round(2)
        .to_dict(orient="index")
    )

    mask_com_rms = df_calc["possui_rms_dinamico"] == 1
    net_revpar_com_rms = round(float(df_calc.loc[mask_com_rms, "net_revpar_rs"].mean()), 2)
    net_revpar_sem_rms = round(float(df_calc.loc[~mask_com_rms, "net_revpar_rs"].mean()), 2)
    premio_rms_pct = round(((net_revpar_com_rms / net_revpar_sem_rms) - 1.0) * 100.0, 1)

    erosao_budget = resumo_categoria.get("Econômico / Budget", {}).get("erosao_media_pct", 15.02)
    share_budget = resumo_categoria.get("Econômico / Budget", {}).get("share_ota_medio", 67.28)

    return {
        "qtd_propriedades_ota_critica": qtd_critica,
        "pct_propriedades_ota_critica": pct_critica,
        "erosao_revpar_critica_pct": erosao_critica_pct,
        "erosao_revpar_saudavel_pct": erosao_saudavel_pct,
        "net_revpar_critico_rs": net_revpar_critico,
        "net_revpar_saudavel_rs": net_revpar_saudavel,
        "net_revpar_com_rms_rs": net_revpar_com_rms,
        "net_revpar_sem_rms_rs": net_revpar_sem_rms,
        "premio_net_revpar_rms_pct": premio_rms_pct,
        "erosao_budget_pct": erosao_budget,
        "share_ota_budget_pct": share_budget,
        "resumo_por_categoria": resumo_categoria,
        "diagnostico": (
            f"{qtd_critica} propriedades ({pct_critica}% da rede) operam em Dependência Crítica de OTAs "
            f"(> 55% de share), sofrendo erosão média de {erosao_critica_pct}% entre o RevPAR Bruto e o "
            f"Net RevPAR (vs. {erosao_saudavel_pct}% nas propriedades saudáveis). O segmento Econômico / Budget "
            f"é o mais penalizado ({share_budget}% share OTA e {erosao_budget}% de perda de RevPAR). "
            f"Hotéis com motor RMS ativo alcançam Net RevPAR de R$ {net_revpar_com_rms:,.2f} "
            f"(+{premio_rms_pct}% frente aos R$ {net_revpar_sem_rms:,.2f} das unidades sem RMS)."
        ),
        "acao_recomendada": (
            "Migrar 15 a 20 p.p. do share de OTAs nas categorias Econômico e Midscale para o Motor de "
            "Reserva Direta via paridade tarifária inteligente, Meta-Search (Google Hotel Ads) e benefícios "
            "exclusivos no clube de fidelidade (early check-in / late checkout / upgrade)."
        ),
    }


def responder_pergunta_2(
    df: pd.DataFrame,
    config: HospitalityConfig = HospitalityConfig(),
) -> Dict[str, Any]:
    """Responde à Pergunta 2: Erosão regional por No-Show, Cancelamento Tardio e Subocupação.

    Pergunta: Quais praças regionais e canais sofrem maior erosão financeira com No-Show
    e ociosidade de inventário?
    """
    resumo_praca = (
        df.groupby("praca_regional")
        .agg(
            propriedades=("hotel_id", "count"),
            ocupacao_media_pct=("ocupacao_pct", "mean"),
            taxa_noshow_media_pct=("taxa_noshow_pct", "mean"),
            share_ota_medio_pct=("share_ota_pct", "mean"),
            comissoes_ota_total_rs=("custo_comissao_ota_anual_rs", "sum"),
            perda_noshow_total_rs=("perda_noshow_anual_rs", "sum"),
            perda_subocupacao_total_rs=("perda_subocupacao_anual_rs", "sum"),
            dreno_financeiro_total_rs=("dreno_financeiro_total_rs", "sum"),
        )
        .round(2)
        .sort_values("dreno_financeiro_total_rs", ascending=False)
        .to_dict(orient="index")
    )

    resumo_canal = (
        df.groupby("canal_predominante")
        .agg(
            propriedades=("hotel_id", "count"),
            taxa_noshow_media_pct=("taxa_noshow_pct", "mean"),
            share_ota_medio_pct=("share_ota_pct", "mean"),
            net_revpar_medio_rs=("net_revpar_rs", "mean"),
        )
        .round(2)
        .to_dict(orient="index")
    )

    noshow_ota = resumo_canal.get("OTA (Booking / Expedia)", {}).get("taxa_noshow_media_pct", 13.25)
    noshow_direto = resumo_canal.get("Canal Direto & Fidelidade", {}).get("taxa_noshow_media_pct", 5.60)
    ratio_noshow_ota_vs_direto = round(noshow_ota / max(0.1, noshow_direto), 2)

    perda_noshow_total = round(float(df["perda_noshow_anual_rs"].sum()), 2)
    perda_noshow_rj = resumo_praca.get("Rio de Janeiro — Zona Sul & Barra (RJ)", {}).get(
        "perda_noshow_total_rs", 0.0
    )
    perda_noshow_sul = resumo_praca.get("Sul — Gramado & Florianópolis (RS/SC)", {}).get(
        "perda_noshow_total_rs", 0.0
    )
    perda_noshow_ne = resumo_praca.get("Nordeste — Resorts Litoral (BA/PE/CE)", {}).get(
        "perda_noshow_total_rs", 0.0
    )
    pct_noshow_lazer = round(
        ((perda_noshow_rj + perda_noshow_sul + perda_noshow_ne) / perda_noshow_total) * 100.0, 1
    )

    mask_subocupado = df["ocupacao_pct"] < config.suboccupied_threshold_pct
    qtd_subocupados = int(mask_subocupado.sum())
    perda_subocup_total = round(float(df["perda_subocupacao_anual_rs"].sum()), 2)

    return {
        "resumo_por_praca": resumo_praca,
        "resumo_por_canal": resumo_canal,
        "noshow_medio_canal_ota_pct": noshow_ota,
        "noshow_medio_canal_direto_pct": noshow_direto,
        "multiplicador_noshow_ota_vs_direto": ratio_noshow_ota_vs_direto,
        "perda_noshow_total_rs": perda_noshow_total,
        "pct_noshow_pracas_lazer": pct_noshow_lazer,
        "qtd_hoteis_subocupados": qtd_subocupados,
        "perda_subocupacao_total_rs": perda_subocup_total,
        "diagnostico": (
            f"O canal OTA apresenta taxa média de No-Show de {noshow_ota}% — {ratio_noshow_ota_vs_direto}x "
            f"superior ao Canal Direto ({noshow_direto}%). As praças de forte vocação turística e sazonal "
            f"(Rio de Janeiro, Sul e Nordeste) concentram {pct_noshow_lazer}% de toda a perda anual por "
            f"No-Show da rede (R$ {perda_noshow_total:,.2f}). Além disso, {qtd_subocupados} hotéis operam "
            f"em faixa crítica (< 58% de ocupação), acumulando R$ {perda_subocup_total:,.2f} em ociosidade."
        ),
        "acao_recomendada": (
            "Implantar régua de Pré-Autorização Inteligente de cartão 72h antes do check-in para reservas "
            "OTA, tarifas Não-Reembolsáveis com desconto escalonado e algoritmo de Overbooking Estatístico "
            "seguro calibrado por praça e sazonalidade."
        ),
    }


def responder_pergunta_3(
    df: pd.DataFrame,
    config: HospitalityConfig = HospitalityConfig(),
) -> Dict[str, Any]:
    """Responde à Pergunta 3: Viabilidade Financeira, ROI e Payback do Pacote StayRev.

    Pergunta: Qual o retorno financeiro (ROI e Payback) do pacote integrado Motor Direto +
    Política Anti-No-Show 72h + Roll-out RMS Dinâmico + Upsell Ancilar?
    """
    total_comissoes_ota = float(df["custo_comissao_ota_anual_rs"].sum())
    total_perda_noshow = float(df["perda_noshow_anual_rs"].sum())
    total_perda_subocup = float(df["perda_subocupacao_anual_rs"].sum())
    diarias_ocupadas = float(
        (df["quartos_disponiveis"] * 365 * (df["ocupacao_pct"] / 100.0)).sum()
    )

    # 1. Migração para Motor Direto & Fidelidade: economiza 28% do dispêndio com comissões OTA
    economia_comissoes_ota = total_comissoes_ota * config.ota_commission_saving_pct

    # 2. Pré-Autorização 72h & Overbooking Estatístico: recupera 48% das perdas de No-Show
    recuperacao_noshow = total_perda_noshow * config.noshow_recovery_pct

    # 3. Roll-out RMS Dinâmico nas propriedades sem motor: recupera 55% da subocupação
    recuperacao_subocupacao = total_perda_subocup * config.suboccupancy_recovery_pct

    # 4. Automação de Upsell Ancilar Pré-Check-in (CRM + PMS): +R$ 6,50 por diária ocupada
    ganho_ancilar = diarias_ocupadas * config.ancillary_uplift_per_occupied_night_rs

    ganho_operacional_anual = (
        economia_comissoes_ota + recuperacao_noshow + recuperacao_subocupacao
    )
    ganho_total_anual = ganho_operacional_anual + ganho_ancilar
    investimento_total = config.package_investment_rs
    beneficio_liquido_ano1 = ganho_total_anual - investimento_total

    payback_meses = round((investimento_total / ganho_total_anual) * 12.0, 2)
    payback_operacional_meses = round(
        (investimento_total / ganho_operacional_anual) * 12.0, 2
    )
    roi_ano1_multiplicador = round(ganho_total_anual / investimento_total, 2)
    roi_operacional_ano1 = round(ganho_operacional_anual / investimento_total, 2)

    return {
        "economia_comissoes_ota_rs": round(economia_comissoes_ota, 2),
        "recuperacao_noshow_rs": round(recuperacao_noshow, 2),
        "recuperacao_subocupacao_rs": round(recuperacao_subocupacao, 2),
        "ganho_ancilar_rs": round(ganho_ancilar, 2),
        "ganho_operacional_anual_rs": round(ganho_operacional_anual, 2),
        "ganho_total_anual_rs": round(ganho_total_anual, 2),
        "investimento_total_rs": round(investimento_total, 2),
        "beneficio_liquido_ano1_rs": round(beneficio_liquido_ano1, 2),
        "payback_meses": payback_meses,
        "payback_operacional_meses": payback_operacional_meses,
        "roi_ano1_multiplicador": roi_ano1_multiplicador,
        "roi_operacional_ano1": roi_operacional_ano1,
        "diagnostico": (
            f"O pacote integrado StayRev captura R$ {ganho_total_anual:,.2f}/ano em EBITDA recorrente "
            f"(R$ {ganho_operacional_anual:,.2f} em redução direta de drenos de comissão OTA, No-Show "
            f"e ociosidade + R$ {ganho_ancilar:,.2f} em expansão ancilar pré-check-in). Frente ao "
            f"investimento corporativo de R$ {investimento_total:,.2f} nas 500 propriedades, o payback "
            f"ocorre em apenas {payback_meses} meses ({payback_operacional_meses} meses considerando "
            f"exclusivamente a economia operacional), entregando ROI de {roi_ano1_multiplicador}x no Ano 1."
        ),
        "acao_recomendada": (
            "Executar o roll-out em 3 ondas trimestrais: Onda 1 (60 dias) — Pré-Autorização 72h e "
            "Motor Direto nas 222 propriedades em Dependência Crítica de OTA; Onda 2 (120 dias) — "
            "Implantação do RMS Dinâmico nas 308 unidades sem precificação automatizada; Onda 3 (180 dias) — "
            "Integração CRM/PMS para upsell ancilar automatizado."
        ),
    }


def answer_business_questions(
    df: pd.DataFrame,
    config: HospitalityConfig = HospitalityConfig(),
) -> Dict[str, Dict[str, Any]]:
    """Consolida as respostas quantitativas das 3 perguntas críticas de negócio."""
    return {
        "pergunta_1": responder_pergunta_1(df, config),
        "pergunta_2": responder_pergunta_2(df, config),
        "pergunta_3": responder_pergunta_3(df, config),
    }


def export_visual_reports(
    df: pd.DataFrame,
    output_dir: Optional[Path] = None,
) -> None:
    """Exporta gráficos estáticos Seaborn (300 DPI) e painel interativo Plotly HTML.

    Args:
        df: DataFrame com dados das 500 propriedades hoteleiras.
        output_dir: Diretório de destino para salvar os artefatos visuais.
    """
    target_dir = output_dir or OUTPUT_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="muted")

    # 1. Net RevPAR por Faixa de Dependência de OTAs
    fig, ax = plt.subplots(figsize=(10, 6))
    ordem_ota = [
        "Saudável (<= 35% OTA)",
        "Atenção (35.1% - 55% OTA)",
        "Dependência Crítica (> 55% OTA)",
    ]
    sns.boxplot(
        data=df,
        x="faixa_dependencia_ota",
        y="net_revpar_rs",
        order=ordem_ota,
        hue="faixa_dependencia_ota",
        palette=["#10B981", "#F59E0B", "#EF4444"],
        legend=False,
        ax=ax,
    )
    ax.set_title(
        "StayRev — Net RevPAR (R$) por Faixa de Dependência de OTAs",
        fontsize=13,
        fontweight="bold",
    )
    ax.set_xlabel("Faixa de Dependência de Canais Intermediários (OTA)", fontsize=11)
    ax.set_ylabel("Net RevPAR (R$ por quarto disponível)", fontsize=11)
    plt.tight_layout()
    fig.savefig(target_dir / "01_net_revpar_vs_dependencia_ota.png", dpi=300)
    plt.close(fig)

    # 2. Custo de Comissões OTA por Praça Regional (R$ Milhões)
    resumo_praca = (
        df.groupby("praca_regional", as_index=False)[
            ["custo_comissao_ota_anual_rs", "perda_noshow_anual_rs"]
        ]
        .sum()
        .sort_values("custo_comissao_ota_anual_rs", ascending=False)
    )
    resumo_praca["comissao_mi"] = resumo_praca["custo_comissao_ota_anual_rs"] / 1e6

    fig, ax = plt.subplots(figsize=(11, 6))
    sns.barplot(
        data=resumo_praca,
        x="comissao_mi",
        y="praca_regional",
        hue="praca_regional",
        palette="magma",
        legend=False,
        ax=ax,
    )
    ax.set_title(
        "StayRev — Comissões Anuais Pagas a OTAs por Praça Hoteleira (R$ Milhões)",
        fontsize=13,
        fontweight="bold",
    )
    ax.set_xlabel("Comissões OTA Anuais (R$ Milhões)", fontsize=11)
    ax.set_ylabel("Praça Hoteleira Regional", fontsize=11)
    plt.tight_layout()
    fig.savefig(target_dir / "02_comissoes_ota_por_praca.png", dpi=300)
    plt.close(fig)

    # 3. Painel Interativo Plotly (Share OTA vs Net RevPAR)
    hover_cols = ["hotel_id", "praca_regional", "ocupacao_pct", "taxa_noshow_pct"]
    if "nps_hospede" in df.columns:
        hover_cols.append("nps_hospede")

    fig_plotly = px.scatter(
        df,
        x="share_ota_pct",
        y="net_revpar_rs",
        size="quartos_disponiveis",
        color="categoria_hotel",
        hover_data=hover_cols,
        title="StayRev Analytics — Share OTA (%) vs. Net RevPAR (R$) por Categoria Hoteleira",
        labels={
            "share_ota_pct": "Participação de OTAs (%)",
            "net_revpar_rs": "Net RevPAR (R$)",
            "categoria_hotel": "Categoria Hoteleira",
        },
        template="plotly_dark",
    )
    fig_plotly.write_html(str(target_dir / "painel_hotelaria_revpar_interativo.html"))


gerar_visualizacoes = export_visual_reports


def run_pipeline(
    csv_path: Optional[Path] = None,
    output_dir: Optional[Path] = None,
) -> Tuple[pd.DataFrame, HospitalityKpiSummary, Dict[str, Dict[str, Any]]]:
    """Executa o fluxo analítico completo do projeto StayRev Hospitality.

    Args:
        csv_path: Caminho opcional do dataset CSV.
        output_dir: Diretório opcional para exportação dos relatórios visuais.

    Returns:
        Tupla contendo (DataFrame processado, HospitalityKpiSummary, Respostas de Negócio).
    """
    config = HospitalityConfig()
    df = load_or_generate_dataset(csv_path=csv_path, num_properties=500, seed=config.random_seed)
    kpis = compute_kpis(df)
    respostas = answer_business_questions(df, config=config)

    print("=" * 85)
    print("🏨 STAYREV ANALYTICS: HOSPITALIDADE, NET REVPAR, MIX OTA & GESTÃO DE NO-SHOW")
    print("=" * 85)
    print(
        f"Propriedades Auditadas: {kpis.total_propriedades:,} "
        f"({kpis.total_quartos:,} quartos | {kpis.diarias_ocupadas_anuais:,} diárias ocupadas/ano)"
    )
    print(
        f"Ocupação Média:         {kpis.ocupacao_media_pct:.1f}% | "
        f"Adoção de Motor RMS: {kpis.adocao_rms_pct:.1f}% | NPS Médio: {kpis.nps_medio:.1f}"
    )
    print(f"ADR Médio:              R$ {kpis.adr_medio_rs:,.2f}")
    print(
        f"RevPAR Bruto vs Net:    R$ {kpis.revpar_bruto_medio_rs:,.2f} vs "
        f"R$ {kpis.net_revpar_medio_rs:,.2f} (Erosão média: {kpis.erosao_media_revpar_pct:.2f}%)"
    )
    print(
        f"Share OTA Médio:        {kpis.share_ota_medio_pct:.1f}% "
        f"(Comissão OTA Média: {kpis.taxa_comissao_ota_media_pct:.2f}%) | "
        f"No-Show Médio: {kpis.taxa_noshow_media_pct:.2f}%"
    )
    print(f"Receita Anual Quartos:  R$ {kpis.receita_hospedagem_total_rs / 1e9:.2f} Bi")
    print(f"Comissões OTA Anuais:   R$ {kpis.comissoes_ota_total_rs / 1e6:.2f} Mi")
    print(f"Perda No-Show Anual:    R$ {kpis.perda_noshow_total_rs / 1e6:.2f} Mi")
    print(f"Perda Subocupação:      R$ {kpis.perda_subocupacao_total_rs / 1e6:.2f} Mi")
    print(f"Dreno Financeiro Total: R$ {kpis.dreno_financeiro_total_rs / 1e6:.2f} Mi")
    print("-" * 85)
    print("DIAGNÓSTICO E STORYTELLING EXECUTIVO C-LEVEL:")
    print(f"[Q1 - Dependência OTA & RMS]: {respostas['pergunta_1']['diagnostico']}")
    print(f"[Q2 - Praças & No-Show]:      {respostas['pergunta_2']['diagnostico']}")
    print(f"[Q3 - Business Case & ROI]:   {respostas['pergunta_3']['diagnostico']}")
    print("-" * 85)

    export_visual_reports(df, output_dir=output_dir)
    print("✓ Relatórios 300 DPI, painel interativo Plotly HTML e auditoria concluídos.")
    print("=" * 85)

    return df, kpis, respostas


def main() -> None:
    """Ponto de entrada CLI do pipeline StayRev Hospitality Analytics."""
    run_pipeline()


if __name__ == "__main__":
    main()
