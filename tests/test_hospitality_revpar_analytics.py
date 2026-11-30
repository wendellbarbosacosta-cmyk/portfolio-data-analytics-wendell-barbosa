"""
Test Suite: StayRev Hospitality & RevPAR Analytics Pipeline (Portfolio Integration).

Valida a integridade matemática, regras de negócio hoteleiras (USALI / STR Benchmarks),
funções de classificação escalares e vetorizadas (NumPy select), consistência estatística
do dataset de 500 propriedades e modelagem financeira das 3 perguntas executivas.
"""

import os
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import pytest

MODULE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "11_stayrev_hospitality_revpar"))
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if MODULE_DIR not in sys.path:
    sys.path.insert(0, MODULE_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from pipeline_hospitality_revpar_analytics import (
    HospitalityConfig,
    HospitalityKpiSummary,
    classify_occupancy_tier,
    classify_occupancy_tier_vectorized,
    classify_ota_dependency,
    classify_ota_dependency_vectorized,
    generate_hospitality_dataset,
    load_or_generate_dataset,
    compute_kpis,
    calcular_kpis_executivos,
    responder_pergunta_1,
    responder_pergunta_2,
    responder_pergunta_3,
    export_visual_reports,
)


@pytest.fixture(scope="module")
def sample_dataset() -> pd.DataFrame:
    """Fixture com dataset sintético determinístico de 60 propriedades."""
    return generate_hospitality_dataset(num_properties=60, seed=42)


@pytest.fixture(scope="module")
def real_dataset() -> pd.DataFrame:
    """Fixture que carrega o dataset oficial calibrado (500 propriedades)."""
    csv_path = Path(MODULE_DIR) / "dataset_hotelaria_revpar_propriedades.csv"
    return load_or_generate_dataset(csv_path=csv_path)


def test_hospitality_config_defaults():
    """Valida se os parâmetros estratégicos de negócio permanecem íntegros."""
    config = HospitalityConfig()
    assert config.random_seed == 42
    assert config.suboccupied_threshold_pct == 58.0
    assert config.high_demand_threshold_pct == 80.0
    assert config.healthy_ota_threshold_pct == 35.0
    assert config.critical_ota_threshold_pct == 55.0
    assert config.direct_channel_cost_pct == 0.032
    assert config.noshow_unrecovered_factor == 0.62
    assert config.suboccupancy_margin_factor == 0.45
    assert config.ota_commission_saving_pct == 0.28
    assert config.noshow_recovery_pct == 0.48
    assert config.suboccupancy_recovery_pct == 0.55
    assert config.ancillary_uplift_per_occupied_night_rs == 6.50
    assert config.package_investment_rs == 145_000_000.0


def test_classify_occupancy_tier_scalar_and_vectorized():
    """Testa equivalência exata entre classificação escalar e vetorizada de ocupação."""
    assert classify_occupancy_tier(57.9) == "Subocupado (< 58%)"
    assert classify_occupancy_tier(58.0) == "Equilíbrio (58% - 79.9%)"
    assert classify_occupancy_tier(79.9) == "Equilíbrio (58% - 79.9%)"
    assert classify_occupancy_tier(80.0) == "Alta Demanda (>= 80%)"

    series = pd.Series([45.0, 57.9, 58.0, 70.0, 79.9, 80.0, 91.5])
    expected = [
        "Subocupado (< 58%)",
        "Subocupado (< 58%)",
        "Equilíbrio (58% - 79.9%)",
        "Equilíbrio (58% - 79.9%)",
        "Equilíbrio (58% - 79.9%)",
        "Alta Demanda (>= 80%)",
        "Alta Demanda (>= 80%)",
    ]
    assert classify_occupancy_tier_vectorized(series).tolist() == expected


def test_classify_ota_dependency_scalar_and_vectorized():
    """Testa equivalência exata entre classificação escalar e vetorizada de dependência OTA."""
    assert classify_ota_dependency(35.0) == "Saudável (<= 35% OTA)"
    assert classify_ota_dependency(35.1) == "Atenção (35.1% - 55% OTA)"
    assert classify_ota_dependency(55.0) == "Atenção (35.1% - 55% OTA)"
    assert classify_ota_dependency(55.1) == "Dependência Crítica (> 55% OTA)"

    series = pd.Series([22.0, 35.0, 35.1, 48.0, 55.0, 55.1, 78.0])
    expected = [
        "Saudável (<= 35% OTA)",
        "Saudável (<= 35% OTA)",
        "Atenção (35.1% - 55% OTA)",
        "Atenção (35.1% - 55% OTA)",
        "Atenção (35.1% - 55% OTA)",
        "Dependência Crítica (> 55% OTA)",
        "Dependência Crítica (> 55% OTA)",
    ]
    assert classify_ota_dependency_vectorized(series).tolist() == expected


def test_dataset_generation_shape_and_columns(sample_dataset: pd.DataFrame):
    """Verifica se o gerador 100% vetorizado produz todas as 22 colunas sem nulos."""
    assert len(sample_dataset) == 60
    expected_cols = [
        "hotel_id",
        "praca_regional",
        "categoria_hotel",
        "canal_predominante",
        "quartos_disponiveis",
        "ocupacao_pct",
        "faixa_ocupacao",
        "adr_rs",
        "revpar_bruto_rs",
        "share_ota_pct",
        "faixa_dependencia_ota",
        "taxa_comissao_ota_pct",
        "net_revpar_rs",
        "receita_ancilar_diaria_rs",
        "taxa_noshow_pct",
        "possui_rms_dinamico",
        "receita_hospedagem_anual_rs",
        "custo_comissao_ota_anual_rs",
        "perda_noshow_anual_rs",
        "perda_subocupacao_anual_rs",
        "dreno_financeiro_total_rs",
        "nps_hospede",
    ]
    for col in expected_cols:
        assert col in sample_dataset.columns
    assert sample_dataset.isna().sum().sum() == 0


def test_dataset_mathematical_and_financial_integrity(real_dataset: pd.DataFrame):
    """Valida a consistência algébrica de RevPAR Bruto, Net RevPAR e Dreno Financeiro."""
    revpar_calculado = (real_dataset["adr_rs"] * (real_dataset["ocupacao_pct"] / 100.0)).round(2)
    assert np.all(np.isclose(real_dataset["revpar_bruto_rs"], revpar_calculado, atol=0.02))

    custo_dist = (
        (real_dataset["share_ota_pct"] / 100.0) * (real_dataset["taxa_comissao_ota_pct"] / 100.0)
        + ((100.0 - real_dataset["share_ota_pct"]) / 100.0) * 0.032
    )
    net_revpar_calculado = (real_dataset["revpar_bruto_rs"] * (1.0 - custo_dist)).round(2)
    assert np.all(np.isclose(real_dataset["net_revpar_rs"], net_revpar_calculado, atol=0.02))
    assert (real_dataset["net_revpar_rs"] < real_dataset["revpar_bruto_rs"]).all()

    dreno_calculado = (
        real_dataset["custo_comissao_ota_anual_rs"]
        + real_dataset["perda_noshow_anual_rs"]
        + real_dataset["perda_subocupacao_anual_rs"]
    )
    assert np.all(np.isclose(real_dataset["dreno_financeiro_total_rs"], dreno_calculado, atol=1.0))


def test_compute_kpis_accuracy(real_dataset: pd.DataFrame):
    """Verifica a exatidão da consolidação de KPIs executivos."""
    kpis = compute_kpis(real_dataset)
    assert isinstance(kpis, HospitalityKpiSummary)
    assert kpis.total_propriedades == 500
    assert kpis.total_quartos == int(real_dataset["quartos_disponiveis"].sum())
    assert 68.0 <= kpis.ocupacao_media_pct <= 76.0
    assert kpis.revpar_bruto_medio_rs > kpis.net_revpar_medio_rs
    assert 10.0 <= kpis.erosao_media_revpar_pct <= 14.0
    assert np.isclose(
        kpis.dreno_financeiro_total_rs,
        real_dataset["dreno_financeiro_total_rs"].sum(),
        atol=1.0,
    )

    kpis_dict = calcular_kpis_executivos(real_dataset)
    assert kpis_dict["total_propriedades"] == 500.0
    assert np.isclose(kpis_dict["dreno_total_rs"], kpis.dreno_financeiro_total_rs, atol=1.0)


def test_pergunta_1_ota_dependency_and_rms_impact(real_dataset: pd.DataFrame):
    """Valida a Pergunta 1: erosão de Net RevPAR por OTAs e prêmio do motor RMS."""
    p1 = responder_pergunta_1(real_dataset)
    assert p1["qtd_propriedades_ota_critica"] > 180
    assert p1["erosao_revpar_critica_pct"] > 13.0
    assert p1["erosao_revpar_critica_pct"] > p1["erosao_revpar_saudavel_pct"]
    assert p1["net_revpar_com_rms_rs"] > p1["net_revpar_sem_rms_rs"]
    assert p1["premio_net_revpar_rms_pct"] > 30.0
    assert "Motor de Reserva Direta" in p1["acao_recomendada"]


def test_pergunta_2_regional_noshow_and_suboccupancy(real_dataset: pd.DataFrame):
    """Valida a Pergunta 2: concentração de No-Show no canal OTA e praças de lazer."""
    p2 = responder_pergunta_2(real_dataset)
    assert p2["noshow_medio_canal_ota_pct"] > 12.0
    assert p2["noshow_medio_canal_direto_pct"] < 7.0
    assert p2["multiplicador_noshow_ota_vs_direto"] > 2.0
    assert p2["pct_noshow_pracas_lazer"] > 60.0
    assert p2["qtd_hoteis_subocupados"] > 0
    assert "Pré-Autorização" in p2["acao_recomendada"]


def test_pergunta_3_package_roi_and_payback(real_dataset: pd.DataFrame):
    """Valida a Pergunta 3: viabilidade econômico-financeira, payback < 6m e ROI > 2x."""
    p3 = responder_pergunta_3(real_dataset)
    assert p3["economia_comissoes_ota_rs"] > 250_000_000.0
    assert p3["recuperacao_noshow_rs"] > 250_000_000.0
    assert p3["ganho_operacional_anual_rs"] > 600_000_000.0
    assert p3["ganho_total_anual_rs"] > 750_000_000.0
    assert p3["payback_meses"] < 6.0
    assert p3["payback_operacional_meses"] < 6.0
    assert p3["roi_ano1_multiplicador"] >= 2.0
    assert p3["roi_operacional_ano1"] >= 2.0


def test_export_visual_reports(tmp_path: Path, sample_dataset: pd.DataFrame):
    """Garante que a rotina de exportação gera os 2 gráficos PNG (300 DPI) e o HTML Plotly."""
    export_visual_reports(sample_dataset, output_dir=tmp_path)
    png1 = tmp_path / "01_net_revpar_vs_dependencia_ota.png"
    png2 = tmp_path / "02_comissoes_ota_por_praca.png"
    html = tmp_path / "painel_hotelaria_revpar_interativo.html"
    assert png1.exists() and png1.stat().st_size > 10_000
    assert png2.exists() and png2.stat().st_size > 10_000
    assert html.exists() and html.stat().st_size > 10_000
