# 🏨 StayRev Analytics — Hospitalidade, Net RevPAR, Comissões OTA & Gestão de No-Show

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Pandas](https://img.shields.io/badge/Pandas-Vectorized%20Pipeline-150458?style=for-the-badge&logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![NumPy](https://img.shields.io/badge/NumPy-High%20Performance-013243?style=for-the-badge&logo=numpy&logoColor=white)](https://numpy.org/)
[![Seaborn](https://img.shields.io/badge/Seaborn-300%20DPI%20Charts-4C72B0?style=for-the-badge)](https://seaborn.pydata.org/)
[![Plotly](https://img.shields.io/badge/Plotly-Interactive%20HTML-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)](https://plotly.com/)
[![Pytest](https://img.shields.io/badge/Pytest-10%2F10%20Passed%20(100%25)-brightgreen?style=for-the-badge&logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![CI Pipeline](https://github.com/wendellbarbosacosta-cmyk/stayrev-hospitality-revpar-projeto/actions/workflows/ci.yml/badge.svg)](https://github.com/wendellbarbosacosta-cmyk/stayrev-hospitality-revpar-projeto/actions)
[![PEP 8](https://img.shields.io/badge/Code%20Style-PEP%208%20Compliant-10B981?style=for-the-badge)](https://peps.python.org/pep-0008/)

> **Projeto Executivo de Data Analytics** — Vertical de Mercado: **Hospitalidade, Redes Hoteleiras & Revenue Management (USALI / STR Benchmarks)**.  
> Auditoria quantitativa de **500 propriedades hoteleiras (79.853 quartos / 21,22 milhões de diárias ocupadas/ano)** distribuídas em **5 praças estratégicas brasileiras**, diagnosticando a erosão do **Net RevPAR** por dependência crítica de OTAs (`> 55%`), perdas por **No-Show / cancelamento tardio** e o retorno financeiro da implantação de **Motor de Reserva Direta + Pré-Autorização 72h + RMS Dinâmico**.

---

## 📌 1. Contexto do Problema de Negócio

Na indústria hoteleira, o inventário de quartos é um **ativo 100% perecível**: uma diária não ocupada naquela noite jamais poderá ser estocada ou recuperada. Apesar disso, redes hoteleiras urbanas e resorts frequentemente gerenciam sua operação olhando apenas para a taxa de ocupação bruta e o RevPAR Bruto, ocultando três grandes vazamentos de EBITDA no P&L (*Uniform System of Accounts for the Lodging Industry — USALI*):

1. **Dependência Crítica de OTAs (*Online Travel Agencies* — Booking.com / Expedia):** Propriedades com mais de **55% das reservas intermediadas** pagam comissões contratuais de **18% a 22,1%** sobre a tarifa diária (ADR), comprimindo severamente o **Net RevPAR** em comparação ao canal direto (custo transacional de gateway/fidelidade de apenas **3,2%**).
2. **Cancelamento Tardio & No-Show Desprotegido (`> 10%`):** Reservas oriundas de OTAs sem pré-autorização bancária ou tarifa escalonada geram desistências de última hora em que até **62% do inventário cancelado** não consegue ser revendido no balcão (*walk-in*).
3. **Precificação Estática (Ausência de *Revenue Management System* — RMS):** Operando com tarifários manuais em **61,6% da rede (308 hotéis)**, as unidades subprecificam datas de pico (congressos, feiras e alta estação) e amargam ociosidade (`< 58%` de ocupação) na baixa temporada.

---

## ⚙️ 2. Arquitetura de Regras de Negócio & KPIs Auditados

| Dimensão Operacional | Regra / Limiar Técnico | Ação Executiva Recomendada |
| :--- | :--- | :--- |
| **Ocupação — Subocupado** | `< 58,0%` | Ativar pacotes dinâmicos, acordos corporativos B2B e tarifas opacas de fim de semana |
| **Ocupação — Equilíbrio** | `58,0% a 79,9%` | Otimizar mix de canais de distribuição e *upsell* de A&B, Spa e suítes superiores |
| **Ocupação — Alta Demanda** | `>= 80,0%` | Restringir allotment de OTAs, elevar ADR via RMS e priorizar reservas diretas |
| **Dependência OTA — Saudável** | `<= 35,0%` | Manter paridade tarifária e régua de retenção no programa de fidelidade próprio |
| **Dependência OTA — Atenção** | `35,1% a 55,0%` | Converter hóspede OTA no check-in com benefícios diretos (*late checkout* / upgrade) |
| **Dependência OTA — Crítica** | `> 55,0%` | Intervenção imediata: Motor Direto + Meta-Search (*Google Hotel Ads*) + trava de comissão |

### Formulação Matemática dos Indicadores (Vetorizada em Pandas/NumPy)

$$\text{RevPAR Bruto} = \text{ADR} \times \left(\frac{\text{Ocupação \%}}{100}\right)$$

$$\text{Custo Efetivo de Distribuição} = \left(\frac{\text{Share OTA \%}}{100} \times \frac{\text{Comissão OTA \%}}{100}\right) + \left(\frac{100 - \text{Share OTA \%}}{100} \times 0,032\right)$$

$$\text{Net RevPAR} = \text{RevPAR Bruto} \times \left(1 - \text{Custo Efetivo de Distribuição}\right)$$

---

## 📊 3. Panorama Consolidado da Rede Auditada (500 Propriedades)

| Indicador Executivo (KPI) | Valor Consolidado | Benchmark / Observação Técnica |
| :--- | :---: | :--- |
| **Inventário Total Auditado** | **500 hotéis (79.853 quartos)** | **21.222.078 diárias ocupadas/ano** nas 5 praças |
| **Taxa de Ocupação Média** | **72,1%** | 37 hotéis subocupados (`< 58%`) e 114 em alta demanda (`>= 80%`) |
| **ADR Médio (*Average Daily Rate*)** | **R\$ 528,53** | Varia de R\$ 266,56 (*Budget*) a R\$ 1.037,55 (*Resort & Luxo*) |
| **RevPAR Bruto vs. Net RevPAR** | **R\$ 388,12 ➔ R\$ 344,54** | **Erosão média de 11,86%** consumida por custos de distribuição |
| **Share OTA Médio & Comissão** | **53,2% (19,90% comissão)** | **222 propriedades (44,4%)** em Dependência Crítica (`> 55%`) |
| **Taxa Média de No-Show** | **10,45%** | **13,25%** no canal OTA vs. **5,60%** no Canal Direto & Fidelidade |
| **Adoção de Motor RMS Dinâmico** | **38,4% (192 hotéis)** | 308 propriedades ainda operam sem precificação algorítmica |
| **Receita Bruta Anual de Hospedagem** | **R\$ 12,91 Bilhões** | Base anual consolidada de diárias ocupadas |
| **Dreno Financeiro Anual Total** | **R\$ 2,008 Bilhões/ano** | **R\$ 1.178,26M** (OTAs) + **R\$ 702,72M** (No-Show) + **R\$ 127,60M** (Ociosidade) |

---

## 🔍 4. Storytelling Executivo — Respostas às 3 Perguntas C-Level

### Q1. Quanto a dependência crítica de OTAs (`> 55%` de share) e a falta de RMS destroem o Net RevPAR por categoria?
* **Diagnóstico Quantitativo:** **222 propriedades (44,4% da rede)** operam em **Dependência Crítica de OTAs** (share médio de **64,94%** e comissão média de **20,30%**), sofrendo uma **erosão de 14,33%** entre o RevPAR Bruto (R\$ 256,64) e o Net RevPAR (R\$ 220,82) — contra apenas **8,29%** de erosão nas propriedades saudáveis (`<= 35% OTA`), cujo Net RevPAR atinge **R\$ 610,33** e o NPS médio chega a **72,7** (vs. **46,3** nas críticas).
* **Recorte por Categoria e Impacto do RMS:** O segmento **Econômico / Budget** é o mais penalizado (**67,28% de share OTA**, apenas **27,69% de adoção de RMS** e **15,02% de erosão do RevPAR**). Em toda a rede, as 192 propriedades que utilizam **RMS Dinâmico** entregam um **Net RevPAR de R\$ 423,94 (+43,7% superior** aos **R\$ 295,04** das 308 unidades sem RMS), além de **+8,13 p.p. em ocupação** (77,13% vs. 69,00%).
* **Decisão Recomendada:** Migrar 15 a 20 p.p. do volume das OTAs nas categorias *Econômico* e *Midscale* para o **Motor de Reserva Direta**, combinando campanhas de *Meta-Search* (*Google Hotel Ads*) e benefícios exclusivos de fidelidade (*early check-in*, *late checkout* e upgrade garantido).

### Q2. Quais praças regionais e canais sofrem maior erosão financeira com No-Show e subocupação?
* **Diagnóstico Quantitativo:** O canal **OTA (Booking / Expedia)** apresenta taxa média de No-Show de **13,25%** — **2,37x superior** ao **Canal Direto & Fidelidade (5,60%)** e ao canal **Corporativo B2B (5,78%)**.
* **Concentração Regional:** As três praças de forte vocação turística e lazer sazonal concentram **68,0% de toda a perda anual por No-Show da rede (R\$ 477,74M de R\$ 702,72M)**:
  * **Rio de Janeiro — Zona Sul & Barra (RJ):** Líder absoluto em perdas de No-Show (**R\$ 188,24M/ano**, taxa média de **11,65%**) + **R\$ 278,85M** em comissões OTA;
  * **Nordeste — Resorts Litoral (BA/PE/CE):** Maior dreno financeiro total (**R\$ 495,46M/ano**), puxado por **R\$ 327,60M** em comissões OTA sobre diárias de alto valor e **R\$ 159,24M** em No-Show;
  * **Sul — Gramado & Florianópolis (RS/SC):** Maior taxa percentual de No-Show (**11,91%**), menor ocupação média (**63,91%**) e **53,6% de toda a perda por subocupação da rede (R\$ 68,43M de R\$ 127,60M)**.
* **Decisão Recomendada:** Implantar **Pré-Autorização Inteligente de cartão 72h antes do check-in** para reservas intermediadas, tarifas não-reembolsáveis com desconto escalonado e algoritmo de **Overbooking Estatístico Calibrado** por curva histórica de comparecimento.

### Q3. Qual o ROI e o Payback do pacote integrado (Motor Direto + Anti-No-Show 72h + RMS Dinâmico + Upsell Ancilar)?
* **Modelagem Financeira do Business Case (Ano 1 — 500 Propriedades):**
  1. **Migração para Canal Direto & Fidelidade (economia de 28% em comissões OTA):** **R\$ 329,91 Milhões/ano**
  2. **Política Anti-No-Show 72h & Overbooking Estatístico (recuperação de 48%):** **R\$ 337,30 Milhões/ano**
  3. **Roll-out do Motor RMS Dinâmico nas 308 unidades sem RMS (recuperação de 55% da ociosidade):** **R\$ 70,18 Milhões/ano**
  4. **Automação de Upsell Ancilar Pré-Check-in via CRM/PMS (+R\$ 6,50 por diária ocupada):** **R\$ 137,94 Milhões/ano**
* **Resultado Executivo Consolidado:**
  * **Benefício Operacional Direto (Redução de Drenos):** **R\$ 737,40 Milhões/ano**
  * **Benefício Total Recorrente (Operacional + Ancilar):** **R\$ 875,34 Milhões/ano**
  * **Investimento Corporativo Total (Capex + Opex Ano 1 — Tecnologia RMS, Motor Direto e Mídia Meta-Search):** **R\$ 145,00 Milhões** (R\$ 290 mil/propriedade)
  * **Payback Simples:** **1,99 meses** (ou **2,36 meses** considerando exclusivamente a economia operacional pura)
  * **ROI no Ano 1:** **6,04x** (**5,09x** puramente operacional), com ganho líquido de **R\$ 730,34 Milhões** já no primeiro exercício.

---

## 📈 5. Artefatos Visuais e Painéis Gerados Automaticamente

A execução do pipeline exporta no diretório `relatorios_hotelaria_revpar/`:

1. **`01_net_revpar_vs_dependencia_ota.png` (300 DPI):** Boxplot executivo evidenciando a queda estrutural do Net RevPAR conforme a propriedade avança da faixa Saudável (`<= 35% OTA`) para Dependência Crítica (`> 55% OTA`).
2. **`02_comissoes_ota_por_praca.png` (300 DPI):** Ranking das 5 praças regionais brasileiras por volume anual de comissões transferidas às OTAs (em R\$ Milhões).
3. **`painel_hotelaria_revpar_interativo.html` (Plotly Dark):** Painel interativo cruzando *Share OTA (%)* versus *Net RevPAR (R\$)*, dimensionado pelo inventário de quartos e colorido por categoria hoteleira.

---

## 🛠️ 6. Engenharia de Software, Vetorização & Como Executar

O código em `pipeline_hospitality_revpar_analytics.py` foi arquitetado seguindo padrões rigorosos de produção:
* **100% Vetorizado (Zero Loops Lento em Python):** Substituição integral de laços iterativos por álgebra matricial NumPy (`np.select`, `np.where`, `np.char.add`), reduzindo o tempo de processamento em mais de 95%.
* **Tipagem Estrita & Imutabilidade:** Uso de `@dataclass(frozen=True)` (`HospitalityConfig` e `HospitalityKpiSummary`) e *type hints* completas.
* **Suite de Testes Automatizados (`pytest`):** 10 testes unitários cobrindo regras escalares/vetorizadas, integridade contábil do dataset, respostas de negócio e geração de gráficos, integrados ao **GitHub Actions CI**.

```bash
# 1. Clonar o repositório dedicado
git clone https://github.com/wendellbarbosacosta-cmyk/stayrev-hospitality-revpar-projeto.git
cd stayrev-hospitality-revpar-projeto

# 2. Criar ambiente virtual e instalar dependências
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Windows PowerShell (ou source .venv/bin/activate no Linux/macOS)
pip install -r requirements.txt

# 3. Executar a suite de testes automatizados (10/10 aprovados)
pytest -v

# 4. Executar o pipeline analítico e gerar gráficos 300 DPI + HTML interativo
python pipeline_hospitality_revpar_analytics.py
```

---

## 👤 Autor

**Wendell Barbosa Costa**  
*Tech Lead & Especialista em Análise de Dados, Engenharia de Analytics e Modelagem de Decisão Executiva*  
* Perfil GitHub: [@wendellbarbosacosta-cmyk](https://github.com/wendellbarbosacosta-cmyk)

---

## 📅 Auditoria e Certificação Técnica
- **Data da Auditoria e Validação:** 30/11/2026
- **Status da Validação:** 10/10 testes unitários automatizados aprovados (Pytest), pipeline analítico 100% vetorizado em Pandas/NumPy e automação CI/CD ativa via GitHub Actions.
