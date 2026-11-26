"""
================================================================================
TORRE DE CONTROLE LOGÍSTICO - NOC PRO V2 (STREAMLIT)
Monitoramento Operacional em Tempo Real • WMS & FULL
Recriação fiel do painel Power BI com tema `Torre de Controle - NOC Pro V2`
e medidas DAX oficiais traduzidas para SQL/Pandas de baixo consumo de RUs.
================================================================================
"""

import os
import sys
import subprocess
import urllib.parse
from datetime import datetime, date, time as dt_time, timedelta, timezone
import numpy as np
import pandas as pd
import streamlit as st
from streamlit.runtime.scriptrunner_utils.script_run_context import get_script_run_ctx
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Auto-executa com `streamlit run` caso executado diretamente via botão Play
if __name__ == "__main__" and get_script_run_ctx() is None:
    sys.exit(
        subprocess.call(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                os.path.abspath(__file__),
                "--server.port",
                "8506",
            ]
        )
    )

# Carrega variáveis de ambiente
load_dotenv()
pasta_bd = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(os.path.join(pasta_bd, ".env")):
    load_dotenv(os.path.join(pasta_bd, ".env"))


def obter_config(chave: str, padrao: str = "") -> str:
    val = os.getenv(chave)
    if val:
        return val
    try:
        if chave in st.secrets:
            return str(st.secrets[chave])
    except Exception:
        pass
    return padrao


# ==============================================================================
# 1. TEMA VISUAL "TORRE DE CONTROLE - NOC PRO V2" (JSON OFICIAL POWER BI)
# ==============================================================================
NOC_BG_PAGE = "#090D16"
NOC_BG_OUTSPACE = "#05080F"
NOC_BG_CARD = "#131C2E"
NOC_BG_HEADER_TABLE = "#0F172A"
NOC_BG_ROW_ALT = "#172236"
NOC_BORDER = "#1E293B"
NOC_CARD_OUTLINE = "#26354D"
NOC_FG = "#F8FAFC"
NOC_TITLE = "#94A3B8"
NOC_LABEL = "#CBD5E1"

# Cores oficiais das 4 colunas operacionais
COLOR_RECEBIMENTO = "#38BDF8"  # Sky Blue
COLOR_ESTOQUE = "#818CF8"      # Indigo
COLOR_EXPEDICAO = "#34D399"    # Emerald
COLOR_FULL = "#FBBF24"         # Amber

st.set_page_config(
    page_title="Torre de Controle Logístico | NOC Pro V2",
    page_icon="🗼",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    f"""
<style>
    .stApp {{
        background-color: {NOC_BG_PAGE};
        color: {NOC_FG};
        font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
    }}
    section[data-testid="stSidebar"] {{
        background-color: {NOC_BG_OUTSPACE} !important;
        border-right: 1px solid {NOC_BORDER};
    }}
    .block-container {{
        padding-top: 0.8rem !important;
        padding-bottom: 1.0rem !important;
        padding-left: 1.2rem !important;
        padding-right: 1.2rem !important;
        max-width: 100% !important;
    }}
    header[data-testid="stHeader"] {{
        background: transparent !important;
        height: 1.5rem !important;
    }}

    /* Barra Superior (Header Principal + 3 KPIs Globais) */
    .top-bar-container {{
        background-color: #0D1322;
        border: 1px solid {NOC_BORDER};
        border-radius: 12px;
        padding: 12px 20px;
        margin-bottom: 14px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        flex-wrap: wrap;
    }}
    .top-bar-title-group {{
        border-left: 4px solid {COLOR_RECEBIMENTO};
        padding-left: 14px;
    }}
    .top-bar-title {{
        color: #FFFFFF;
        font-family: 'Segoe UI Semibold', 'Segoe UI', sans-serif;
        font-size: 1.45rem;
        font-weight: 700;
        letter-spacing: 0.03em;
        line-height: 1.15;
        margin: 0;
    }}
    .top-bar-subtitle {{
        color: #64748B;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-top: 3px;
    }}
    .top-kpis-wrapper {{
        display: flex;
        gap: 14px;
        align-items: center;
        flex-wrap: wrap;
    }}
    .top-kpi-pill {{
        background-color: #060911;
        border: 1px solid {NOC_BORDER};
        border-radius: 10px;
        padding: 8px 22px;
        min-width: 195px;
        text-align: center;
    }}
    .top-kpi-label {{
        color: {NOC_TITLE};
        font-size: 0.80rem;
        font-weight: 600;
        margin-bottom: 2px;
    }}
    .top-kpi-val {{
        color: #FFFFFF;
        font-family: 'Segoe UI Semibold', 'Segoe UI', sans-serif;
        font-size: 1.50rem;
        font-weight: 700;
        line-height: 1.15;
    }}

    /* Colunas Operacionais (Recebimento, Estoque, Expedição, Full) */
    .op-col-panel {{
        background-color: #0D1322;
        border: 1px solid {NOC_BORDER};
        border-radius: 10px;
        padding: 0 12px 14px 12px;
        min-height: 760px;
        display: flex;
        flex-direction: column;
        gap: 12px;
    }}
    .op-col-header {{
        text-align: center;
        padding: 10px 0 6px 0;
        font-size: 0.82rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
    }}

    /* Cards Internos estilo Power BI CardVisual */
    .noc-card {{
        background-color: #0B101D;
        border: 1px solid {NOC_CARD_OUTLINE};
        border-radius: 10px;
        padding: 14px 12px;
        text-align: center;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        width: 100%;
        box-sizing: border-box;
    }}
    .noc-card-label {{
        color: {NOC_TITLE};
        font-family: 'Segoe UI Semibold', 'Segoe UI', sans-serif;
        font-size: 0.92rem;
        font-weight: 600;
        margin-bottom: 8px;
    }}
    .noc-card-value {{
        color: #FFFFFF;
        font-family: 'Segoe UI Semibold', 'Segoe UI', sans-serif;
        font-size: 2.15rem;
        font-weight: 700;
        line-height: 1.1;
    }}
    .noc-card-sub {{
        color: #FFFFFF;
        font-family: 'Segoe UI Semibold', 'Segoe UI', sans-serif;
        font-size: 1.05rem;
        font-weight: 600;
        margin-top: 10px;
    }}
    .noc-card-sub2 {{
        color: #FFFFFF;
        font-family: 'Segoe UI Semibold', 'Segoe UI', sans-serif;
        font-size: 1.05rem;
        font-weight: 600;
        margin-top: 4px;
    }}

    /* Tabela customizada Power BI tableEx */
    .pbi-table-box {{
        background-color: #0B101D;
        border: 1px solid {NOC_CARD_OUTLINE};
        border-radius: 10px;
        padding: 10px 12px;
        overflow: hidden;
        width: 100%;
        box-sizing: border-box;
    }}
    table.pbi-table {{
        width: 100%;
        border-collapse: collapse;
        font-family: 'Segoe UI', sans-serif;
        font-size: 0.86rem;
    }}
    table.pbi-table thead tr {{
        background-color: {NOC_BG_HEADER_TABLE};
        border-bottom: 1px solid {NOC_BORDER};
    }}
    table.pbi-table th {{
        color: #FFFFFF;
        font-weight: 700;
        padding: 6px 8px;
        text-align: left;
        font-size: 0.82rem;
    }}
    table.pbi-table th.num, table.pbi-table td.num {{
        text-align: right;
    }}
    table.pbi-table tbody tr {{
        border-bottom: 1px solid {NOC_BORDER};
        background-color: #0B101D;
    }}
    table.pbi-table tbody tr:nth-child(even) {{
        background-color: #11192B;
    }}
    table.pbi-table td {{
        color: #F1F5F9;
        padding: 5px 8px;
    }}
</style>
""",
    unsafe_allow_html=True,
)


# ==============================================================================
# 2. CONEXÃO DE BANCO DE DADOS E FORMATAÇÃO PT-BR
# ==============================================================================
DB_USUARIO_RAW = obter_config("TIDB_USER", "43qhc5L2Qerir9V.root").strip().strip('"\'')
DB_SENHA_RAW = obter_config("TIDB_PASSWORD", "qJqELOu4NpCUr6ki").strip().strip('"\'')
if not DB_USUARIO_RAW or "3kbc1dPgVMrKgQw" in DB_USUARIO_RAW:
    DB_USUARIO = "43qhc5L2Qerir9V.root"
    DB_SENHA = "qJqELOu4NpCUr6ki"
else:
    DB_USUARIO = DB_USUARIO_RAW
    DB_SENHA = DB_SENHA_RAW
DB_HOST = obter_config("TIDB_HOST", "gateway01.us-east-1.prod.aws.tidbcloud.com").strip().strip('"\'')
DB_PORTA = obter_config("TIDB_PORT", "4000").strip().strip('"\'')
DB_BANCO_RAW = obter_config("TIDB_DATABASE", "wms_analytics").strip().strip('"\'')
DB_BANCO = "wms_analytics" if DB_BANCO_RAW in ("wms_analytics", "wms_analytics1", "") else DB_BANCO_RAW


@st.cache_resource
def obter_engine_tidb():
    perfis_tidb = [
        (DB_USUARIO, DB_SENHA),
        ("43qhc5L2Qerir9V.root", "qJqELOu4NpCUr6ki"),
    ]
    ultimo_eng = None
    for usr, pwd in perfis_tidb:
        if not usr or "3kbc1dPgVMrKgQw" in usr:
            continue
        senha_cod = urllib.parse.quote_plus(pwd)
        url = f"mysql+pymysql://{usr}:{senha_cod}@{DB_HOST}:{DB_PORTA}/{DB_BANCO}"
        eng = create_engine(
            url,
            connect_args={"ssl": {}},
            pool_pre_ping=True,
            pool_recycle=300,
        )
        ultimo_eng = eng
        try:
            with eng.connect() as conn:
                conn.execute(text("SELECT 1"))
            return eng
        except Exception:
            continue
    return ultimo_eng


def fmt_int(val) -> str:
    try:
        return f"{int(round(float(val))):,}".replace(",", ".")
    except Exception:
        return "0"


def fmt_pct(val: float, casas: int = 2) -> str:
    try:
        return f"{float(val):.{casas}f}%".replace(".", ",")
    except Exception:
        return "0,00%"


def fmt_moeda(val: float) -> str:
    try:
        s = f"{float(val):,.2f}"
        return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return "R$ 0,00"


def padronizar_marketplace_dax(transp_raw) -> str:
    """Reproduz exatamente o SWITCH(TRUE(), CONTAINSSTRING(...)) da tabela Fato_Planejamento_Expedição."""
    if pd.isna(transp_raw) or transp_raw is None:
        return ""
    s = str(transp_raw)
    s_low = s.lower()
    if "tiktok" in s_low:
        return "TikTok"
    if (
        "ml" in s_low
        or "mercado livre" in s_low
        or "mercado envio" in s_low
        or " goncargas" in s_low
        or "goncargas" in s_low
        or "meli" in s_low
    ):
        return "Mercado Livre"
    if "shopee" in s_low:
        return "Shopee"
    if "netshoes" in s_low:
        return "Netshoes"
    if "shein" in s_low:
        return "Shein"
    if "nuvemshop" in s_low:
        return "NuvemShop"
    if "magalu" in s_low or "magazine" in s_low:
        return "Magazine Luiza"
    if "amazon" in s_low:
        return "Amazon"
    return s.strip()


# ==============================================================================
# 3. CONSULTA CONSOLIDADA DE BAIXO CONSUMO DE RUs (1 CONEXÃO CACHEADA)
# ==============================================================================
@st.cache_data(ttl=180, show_spinner=False)
def carregar_metricas_torre_logistica(data_ref_iso: str, filtro_lpn_modo: str, modo_exp: str = "Inteligente (Corte 16h às 16h)"):
    """
    Executa todas as medidas DAX da Torre de Controle Logístico em uma única conexão
    no TiDB Cloud, filtrando no SQL apenas a janela necessária para gastar o mínimo de RUs.
    """
    eng = obter_engine_tidb()
    dt_hoje = date.fromisoformat(data_ref_iso)
    # Em DAX: WEEKDAY(_Hoje, 2) = 1 significa Segunda-feira (em Python weekday() == 0)
    dias_voltar = 2 if dt_hoje.weekday() == 0 else 1
    dt_corte_data = dt_hoje - timedelta(days=dias_voltar)
    dt_corte_ts = datetime.combine(dt_corte_data, dt_time(16, 0, 0))
    dt_corte_fim_ts = datetime.combine(dt_hoje, dt_time(16, 0, 0))
    dt_min_busca = (dt_hoje - timedelta(days=7)).isoformat()

    res = {}

    with eng.connect() as conn:
        # ------------------------------------------------------------------
        # 1. FAIXA SUPERIOR & ESTOQUE: dim_ciclica, dim_produto, dim_endereco
        # ------------------------------------------------------------------
        df_ciclica = pd.read_sql(
            text("SELECT contagem, posicao, contado, lost, found, ultimo_update FROM dim_ciclica WHERE contagem IS NOT NULL AND TRIM(contagem) <> ''"),
            conn,
        )
        df_end = pd.read_sql(
            text("SELECT posicao, perfil, is_ocupadas, is_vazia FROM dim_endereco"),
            conn,
        )
        val_estoque_row = conn.execute(
            text("SELECT COALESCE(SUM(valor_imobilizado), 0) FROM dim_produto")
        ).fetchone()
        res["valor_estoque"] = float(val_estoque_row[0] or 0.0)

        # Acuracidade_Ultima_Contagem (MAX(dim_ciclica[contagem]))
        if not df_ciclica.empty:
            ultimo_ciclo_max = str(df_ciclica["contagem"].max())
            df_uc = df_ciclica[df_ciclica["contagem"] == ultimo_ciclo_max]
            soma_contado = float(pd.to_numeric(df_uc["contado"], errors="coerce").fillna(0).sum())
            soma_lost = float(pd.to_numeric(df_uc["lost"], errors="coerce").fillna(0).sum())
            soma_found = float(pd.to_numeric(df_uc["found"], errors="coerce").fillna(0).sum())
            acuracidade = (1.0 - (soma_lost + soma_found) / soma_contado) * 100.0 if soma_contado > 0 else 0.0

            # Progresso Ultima Contagem Cíclica (_ultima_data -> _ultimo_ciclo)
            df_ciclica["ultimo_update_dt"] = pd.to_datetime(df_ciclica["ultimo_update"], errors="coerce")
            ultima_data = df_ciclica["ultimo_update_dt"].max()
            if pd.notna(ultima_data):
                ultimo_ciclo_prog = str(
                    df_ciclica[df_ciclica["ultimo_update_dt"] == ultima_data]["contagem"].max()
                )
            else:
                ultimo_ciclo_prog = ultimo_ciclo_max

            pos_contadas = int(
                df_ciclica[df_ciclica["contagem"] == ultimo_ciclo_prog]["posicao"].dropna().nunique()
            )
            total_posicoes = int(df_end["posicao"].dropna().nunique()) if not df_end.empty else 0
            progresso_ciclica = (pos_contadas / total_posicoes * 100.0) if total_posicoes > 0 else 0.0
        else:
            acuracidade = 0.0
            progresso_ciclica = 0.0

        res["acuracidade_estoque"] = acuracidade
        res["resultado_ciclica"] = acuracidade
        res["progresso_ciclica"] = progresso_ciclica

        # Ocupação Pulmão (DIVIDE([Ocupação Pulmao], [Capacidade Pulmão], 0))
        if not df_end.empty:
            df_pulmao = df_end[df_end["perfil"].astype(str).str.strip().str.lower() == "reserva"]
            if df_pulmao.empty:
                df_pulmao = df_end
            ocup_pulmao = float(pd.to_numeric(df_pulmao["is_ocupadas"], errors="coerce").fillna(0).sum())
            cap_pulmao = float(len(df_pulmao))
            res["ocupacao_pulmao"] = (ocup_pulmao / cap_pulmao * 100.0) if cap_pulmao > 0 else 0.0
        else:
            res["ocupacao_pulmao"] = 0.0

        # ------------------------------------------------------------------
        # 2. RECEBIMENTO: fato_recebimento_detalhado (data_agendamento = TODAY())
        # ------------------------------------------------------------------
        df_rec = pd.read_sql(
            text("""
                SELECT agendado_pecas, agendados_volumes, status, data_agendamento
                FROM fato_recebimento_detalhado
                WHERE DATE(data_agendamento) = :dt_hoje
            """),
            conn,
            params={"dt_hoje": data_ref_iso},
        )
        if not df_rec.empty:
            dem_receb_un = float(pd.to_numeric(df_rec["agendado_pecas"], errors="coerce").fillna(0).sum())
            df_rec_fin = df_rec[df_rec["status"].astype(str).str.strip() == "Finalizado"]
            fin_receb_un = float(pd.to_numeric(df_rec_fin["agendado_pecas"], errors="coerce").fillna(0).sum())
            pct_receb_fin = (fin_receb_un / dem_receb_un * 100.0) if dem_receb_un > 0 else 0.0
            dem_receb_vol = float(pd.to_numeric(df_rec["agendados_volumes"], errors="coerce").fillna(0).sum())
            dem_receb_pal = dem_receb_vol / 15.0
        else:
            dem_receb_un = 0.0
            pct_receb_fin = 0.0
            dem_receb_vol = 0.0
            dem_receb_pal = 0.0

        res["receb_demanda"] = dem_receb_un
        res["receb_finalizado_pct"] = pct_receb_fin
        res["receb_volumes"] = dem_receb_vol
        res["receb_paletes"] = dem_receb_pal

        # ------------------------------------------------------------------
        # 3. ESTOQUE: lpn_armazenagem, tabela_reab, fato_auditoria_wms
        # ------------------------------------------------------------------
        # Demanda Armazenamento: processo IN ('Recebimento', 'Outros') e status = 'Pendente'
        if filtro_lpn_modo in ["Recebimento + Outros (Pendentes)", "Recebimento + Pendente (Padrão Power BI)"]:
            lpn_row = conn.execute(
                text("SELECT COUNT(lpn) FROM lpn_armazenagem WHERE processo IN ('Recebimento', 'Outros') AND status = 'Pendente'")
            ).fetchone()
            res["est_demanda_armazenamento"] = int(lpn_row[0] or 0)
        else:
            df_lpn = pd.read_sql(
                text("SELECT lpn, processo, status FROM lpn_armazenagem"),
                conn,
            )
            if not df_lpn.empty:
                if filtro_lpn_modo in ["Apenas Pendentes (Recebimento/Reab/Outros)", "Apenas Pendentes (Recebimento/Reab)"]:
                    df_lpn_f = df_lpn[
                        (df_lpn["status"].astype(str).str.strip() == "Pendente")
                        & (df_lpn["processo"].astype(str).str.strip().isin(["Recebimento", "Reabastecimento", "Outros"]))
                    ]
                elif filtro_lpn_modo == "Todos com Status Pendente (exceto Checkout Full)":
                    df_lpn_f = df_lpn[
                        (df_lpn["status"].astype(str).str.strip() == "Pendente")
                        & (df_lpn["processo"].astype(str).str.strip().str.lower() != "checkout full")
                    ]
                else:
                    df_lpn_f = df_lpn
                res["est_demanda_armazenamento"] = int(df_lpn_f["lpn"].dropna().count())
            else:
                res["est_demanda_armazenamento"] = 0

        reab_row = conn.execute(
            text("SELECT COUNT(status) FROM tabela_reab")
        ).fetchone()
        res["est_reabastecimentos"] = int(reab_row[0] or 0)

        # Auditorias: status <> 'Finalizado' + filtro visual Data Relativa (última 1 semana incluindo hoje: dt_hoje - 6 dias até dt_hoje)
        dt_ini_aud = (dt_hoje - timedelta(days=6)).isoformat()
        aud_row = conn.execute(
            text("""
                SELECT COUNT(id)
                FROM fato_auditoria_wms
                WHERE status <> 'Finalizado'
                  AND DATE(ultima_atualizacao) >= :dt_ini_aud
                  AND DATE(ultima_atualizacao) <= :dt_hoje
            """),
            {"dt_ini_aud": dt_ini_aud, "dt_hoje": data_ref_iso},
        ).fetchone()
        res["est_auditorias"] = int(aud_row[0] or 0)

        # ------------------------------------------------------------------
        # 4. EXPEDIÇÃO: Fato_Planejamento_Expedição (fato_pedido UNION fato_expedicao)
        # ------------------------------------------------------------------
        df_ped = pd.read_sql(
            text("""
                SELECT
                    numero_pedido,
                    data_pedido,
                    status_pedido,
                    transportadora AS transportadora_original,
                    pedido_cd,
                    qtd_itens AS pecas,
                    data_separacao,
                    data_hora_pedido
                FROM fato_pedido
                WHERE data_pedido >= :dt_min
                   OR DATE(data_separacao) >= :dt_min
                   OR data_hora_pedido >= :dt_corte
            """),
            conn,
            params={"dt_min": dt_min_busca, "dt_corte": dt_corte_ts.strftime("%Y-%m-%d %H:%M:%S")},
        )
        df_exp = pd.read_sql(
            text("""
                SELECT
                    numero AS numero_pedido,
                    data_pedido,
                    'Pendente' AS status_pedido,
                    mkt_place AS transportadora_original,
                    1 AS pedido_cd,
                    pecas,
                    NULL AS data_separacao,
                    NULL AS data_hora_pedido
                FROM fato_expedicao
            """),
            conn,
        )

        # Query indexada em fato_movimentacoes_wms para identificar pedidos expedidos/enviados no Moviments
        # (garante precisão dos Restantes mesmo sem retorno de 'Enviado' na API Pública Oficial)
        df_mov_saida = pd.read_sql(
            text("""
                SELECT DISTINCT TRIM(pedido) AS numero_pedido
                FROM fato_movimentacoes_wms
                WHERE data >= :dt_min_mov
                  AND pedido IS NOT NULL
                  AND TRIM(pedido) <> ''
                  AND (
                      movimentacao IN ('Expedição B2C', 'Finalização de Expedição B2C', 'Criação de Expedição B2C')
                      OR destino IN ('Coleta', 'Envio', 'Enviado')
                      OR (movimentacao IN ('Embalagem', 'Produção B2C') AND destino = 'Expedição')
                  )
            """),
            conn,
            params={"dt_min_mov": f"{dt_min_busca} 00:00:00"},
        )
        pedidos_concluidos_mov = (
            set(df_mov_saida["numero_pedido"].dropna().astype(str).str.strip())
            if not df_mov_saida.empty
            else set()
        )

        # Evita duplicidade caso o pedido de fato_expedicao já tenha entrado em fato_pedido
        if not df_ped.empty and not df_exp.empty:
            peds_em_ped = set(df_ped["numero_pedido"].dropna().astype(str).str.strip())
            df_exp = df_exp[~df_exp["numero_pedido"].astype(str).str.strip().isin(peds_em_ped)].copy()

        df_unida = pd.concat([df_ped, df_exp], ignore_index=True)
        if not df_unida.empty:
            if pedidos_concluidos_mov:
                mask_conc_mov = (
                    df_unida["numero_pedido"].astype(str).str.strip().isin(pedidos_concluidos_mov)
                    & (~df_unida["status_pedido"].astype(str).str.strip().isin(["Coleta", "Expedição", "Enviado", "Cancelado"]))
                )
                if mask_conc_mov.any():
                    df_unida.loc[mask_conc_mov, "status_pedido"] = "Enviado"
            df_unida["transportadora"] = df_unida["transportadora_original"].apply(padronizar_marketplace_dax)
            df_unida["pedido_cd"] = pd.to_numeric(df_unida["pedido_cd"], errors="coerce").fillna(0).astype(int)
            df_unida["pecas"] = pd.to_numeric(df_unida["pecas"], errors="coerce").fillna(0).astype(int)
            df_unida["dt_ped"] = pd.to_datetime(df_unida["data_pedido"], errors="coerce").dt.date
            df_unida["dt_sep"] = pd.to_datetime(df_unida["data_separacao"], errors="coerce").dt.date
            df_unida["dt_hora_ped"] = pd.to_datetime(df_unida["data_hora_pedido"], errors="coerce")

            dt_fim_hoje = datetime.combine(dt_hoje, dt_time(23, 59, 59))
            status_concluidos = ["Coleta", "Expedição", "Enviado", "Cancelado"]

            # Contagem de pré-carga importada após as 16:00 de hoje (e ainda não separada hoje)
            mask_precarga_d1 = (
                (df_unida["pedido_cd"] == 1)
                & (df_unida["dt_hora_ped"] >= dt_corte_fim_ts)
                & (df_unida["dt_hora_ped"] <= dt_fim_hoje)
                & (df_unida["dt_sep"] != dt_hoje)
            )
            pre_carga_d1 = int(df_unida.loc[mask_precarga_d1, "numero_pedido"].dropna().nunique())

            if modo_exp == "Inteligente (Corte 16h às 16h)":
                # 1. Janela fechada de corte (Ontem 16:00 até Hoje 16:00)
                mask_corte = (
                    (df_unida["pedido_cd"] == 1)
                    & (df_unida["dt_hora_ped"] >= dt_corte_ts)
                    & (df_unida["dt_hora_ped"] < dt_corte_fim_ts)
                )
                # 2. Pedidos separados hoje
                mask_sep_hoje = (df_unida["pedido_cd"] == 1) & (df_unida["dt_sep"] == dt_hoje)

                # 3. Backlog pendente de dias anteriores (não finalizado no CD)
                mask_backlog = (
                    (df_unida["pedido_cd"] == 1)
                    & (df_unida["dt_hora_ped"] < dt_corte_ts)
                    & (~df_unida["status_pedido"].astype(str).str.strip().isin(status_concluidos))
                )

                mask_demanda = mask_corte | mask_sep_hoje | mask_backlog
                df_dem_exp = df_unida[mask_demanda].copy()
                demanda_exp_completa = int(df_dem_exp["numero_pedido"].dropna().nunique())
                itens_exp_completo = int(df_dem_exp["pecas"].sum())
                backlog_qtd = int(df_unida.loc[mask_backlog, "numero_pedido"].dropna().nunique())

                # Finalizados avaliados dentro do próprio universo da Demanda do Corte:
                # APENAS pedidos cujo status_pedido realmente já chegou em Coleta, Expedição, Enviado ou Cancelado
                mask_fin_corte = df_dem_exp["status_pedido"].astype(str).str.strip().isin(status_concluidos)
                finalizado_qtd = int(df_dem_exp.loc[mask_fin_corte, "numero_pedido"].dropna().nunique())
                pct_exp_fin = (finalizado_qtd / demanda_exp_completa * 100.0) if demanda_exp_completa > 0 else 0.0
                restantes_exp = max(0, demanda_exp_completa - finalizado_qtd)
            else:
                backlog_qtd = 0
                # Modo DAX Legado (sem trava de 16:00 no fim do dia)
                mask_demanda = (df_unida["pedido_cd"] == 1) & (
                    (df_unida["dt_sep"] == dt_hoje)
                    | ((df_unida["dt_hora_ped"] >= dt_corte_ts) & (df_unida["dt_hora_ped"] <= dt_fim_hoje))
                )
                df_dem_exp = df_unida[mask_demanda].copy()
                demanda_exp_completa = int(df_dem_exp["numero_pedido"].dropna().nunique())
                itens_exp_completo = int(df_dem_exp["pecas"].sum())

                mask_fin = (
                    df_unida["status_pedido"].astype(str).str.strip().isin(status_concluidos)
                    & ((df_unida["dt_sep"] == dt_hoje) | (df_unida["dt_ped"] == dt_hoje))
                )
                finalizado_qtd = int(df_unida.loc[mask_fin, "pedido_cd"].sum())
                pct_exp_fin = (finalizado_qtd / demanda_exp_completa * 100.0) if demanda_exp_completa > 0 else 0.0
                restantes_exp = demanda_exp_completa - finalizado_qtd

            # Tabela Marketplace x Pedidos (DISTINCTCOUNT(numero_pedido))
            if not df_dem_exp.empty:
                df_mkt_exp = (
                    df_dem_exp.groupby("transportadora", as_index=False)["numero_pedido"]
                    .nunique()
                    .rename(columns={"transportadora": "Marketplace", "numero_pedido": "Pedidos"})
                    .sort_values(by="Pedidos", ascending=False)
                )
                df_mkt_exp = df_mkt_exp[df_mkt_exp["Pedidos"] > 0]
            else:
                df_mkt_exp = pd.DataFrame(columns=["Marketplace", "Pedidos"])
        else:
            demanda_exp_completa = 0
            itens_exp_completo = 0
            pct_exp_fin = 0.0
            restantes_exp = 0
            pre_carga_d1 = 0
            backlog_qtd = 0
            df_mkt_exp = pd.DataFrame(columns=["Marketplace", "Pedidos"])

        res["exp_pedidos"] = demanda_exp_completa
        res["exp_finalizados_pct"] = pct_exp_fin
        res["exp_restantes"] = restantes_exp
        res["exp_itens"] = itens_exp_completo
        res["exp_precarga_d1"] = pre_carga_d1
        res["exp_backlog_ped"] = backlog_qtd
        res["exp_tabela_mkt"] = df_mkt_exp

        # ------------------------------------------------------------------
        # 5. FULL: planejamento_full + fato_tarefas_separacao
        # ------------------------------------------------------------------
        df_full = pd.read_sql(
            text("SELECT * FROM planejamento_full"),
            conn,
        )
        try:
            df_tarefas_sep = pd.read_sql(
                text("""
                    SELECT product_quantity, percentage, last_order_pedido
                    FROM fato_tarefas_separacao
                    WHERE last_order_pedido IS NOT NULL AND TRIM(last_order_pedido) <> ''
                """),
                conn,
            )
        except Exception:
            df_tarefas_sep = pd.DataFrame(columns=["product_quantity", "percentage", "last_order_pedido"])

        colunas_tab_full = ["Pedido", "Marketplace", "Separação", "Data de Coleta"]
        if not df_full.empty:
            df_full["pecas"] = pd.to_numeric(df_full["pecas"], errors="coerce").fillna(0)
            df_full["demanda"] = pd.to_numeric(df_full["demanda"], errors="coerce").fillna(0)
            # Normalização em maiúsculas para evitar erro de case sensitivity (ex: 'SKU Não Encontrado' vs 'SKU NÃO ENCONTRADO')
            df_full["status_clean"] = df_full["status"].fillna("").astype(str).str.strip().str.upper()

            status_dem_full = ["EMBALAGEM", "PROGRAMADO", "SKU NÃO ENCONTRADO", "SKU NAO ENCONTRADO"]
            df_full_alvo = df_full[df_full["status_clean"].isin(status_dem_full)].copy()
            demanda_full = float(df_full_alvo["pecas"].sum())
            feito_full = float(df_full_alvo["demanda"].sum())
            restantes_full = demanda_full - feito_full
            pct_full_fin = (feito_full / demanda_full * 100.0) if demanda_full > 0 else 0.0

            if not df_full_alvo.empty:
                df_full_alvo = df_full_alvo[df_full_alvo["pecas"] > 0].copy()
                if "numero" in df_full_alvo.columns:
                    df_full_alvo["Pedido"] = (
                        df_full_alvo["numero"].fillna("-").astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
                    )
                else:
                    df_full_alvo["Pedido"] = "-"

                df_full_alvo["Marketplace"] = df_full_alvo["transporte"].fillna("-").astype(str).str.strip()

                # Calcula % de separação por pedido a partir das tarefas de separação (WaveTask)
                mapa_sep_ped = {}
                if not df_tarefas_sep.empty:
                    pedidos_alvo = set(df_full_alvo["Pedido"].tolist()) - {"-"}
                    acum_ped = {}
                    for _, t_row in df_tarefas_sep.iterrows():
                        tokens = [tok.strip() for tok in str(t_row["last_order_pedido"]).split(",") if tok.strip()]
                        inter = pedidos_alvo.intersection(tokens)
                        if not inter:
                            continue
                        qtd_t = float(pd.to_numeric(t_row["product_quantity"], errors="coerce") or 0.0)
                        pct_t = float(pd.to_numeric(t_row["percentage"], errors="coerce") or 0.0)
                        for p_id in inter:
                            if p_id not in acum_ped:
                                acum_ped[p_id] = [0.0, 0.0, 0.0, 0]  # soma_pond, soma_peso, soma_pct, count
                            acum_ped[p_id][0] += qtd_t * pct_t
                            acum_ped[p_id][1] += qtd_t
                            acum_ped[p_id][2] += pct_t
                            acum_ped[p_id][3] += 1
                    for p_id, (s_pond, s_peso, s_pct, cnt) in acum_ped.items():
                        if s_peso > 0:
                            mapa_sep_ped[p_id] = s_pond / s_peso
                        elif cnt > 0:
                            mapa_sep_ped[p_id] = s_pct / cnt

                df_full_alvo["Separação"] = df_full_alvo["Pedido"].map(mapa_sep_ped).fillna(0.0)

                if "data_coleta" in df_full_alvo.columns:
                    dt_col = pd.to_datetime(df_full_alvo["data_coleta"], errors="coerce")
                    df_full_alvo["_dt_sort"] = dt_col
                    df_full_alvo["Data de Coleta"] = dt_col.dt.strftime("%d/%m/%Y").fillna("-")
                else:
                    df_full_alvo["_dt_sort"] = pd.NaT
                    df_full_alvo["Data de Coleta"] = "-"

                df_mkt_full = (
                    df_full_alvo.sort_values(by=["_dt_sort", "pecas"], ascending=[True, False], na_position="last")
                    [colunas_tab_full]
                    .reset_index(drop=True)
                )
            else:
                df_mkt_full = pd.DataFrame(columns=colunas_tab_full)
        else:
            demanda_full = 0.0
            pct_full_fin = 0.0
            restantes_full = 0.0
            df_mkt_full = pd.DataFrame(columns=colunas_tab_full)

        res["full_demanda"] = demanda_full
        res["full_finalizado_pct"] = pct_full_fin
        res["full_restantes"] = restantes_full
        res["full_tabela_mkt"] = df_mkt_full

    return res


# ==============================================================================
# 4. BARRA LATERAL (CONTROLES OPCIONAIS DE DATA E ATUALIZAÇÃO)
# ==============================================================================
hoje_brt = datetime.now(timezone(timedelta(hours=-3))).date()

with st.sidebar:
    st.markdown(
        f"<div style='color:{COLOR_RECEBIMENTO}; font-size:1.0rem; font-weight:700;'>🗼 TORRE DE CONTROLE LOGÍSTICO</div>",
        unsafe_allow_html=True,
    )
    st.caption("NOC Pro V2 • Monitoramento em Tempo Real")
    st.markdown("---")

    data_ref = st.date_input(
        "📅 Data de Referência (TODAY):",
        value=hoje_brt,
        format="DD/MM/YYYY",
    )

    modo_exp = st.selectbox(
        "Regra de Corte da Expedição:",
        options=[
            "Inteligente (Corte 16h às 16h)",
            "DAX Legado (Aberto após 16h)",
        ],
        index=0,
    )

    filtro_lpn_modo = st.selectbox(
        "Filtro Visual Demanda Armazenamento (LPN):",
        options=[
            "Recebimento + Outros (Pendentes)",
            "Apenas Pendentes (Recebimento/Reab/Outros)",
            "Todos com Status Pendente (exceto Checkout Full)",
            "Contagem Direta (Sem Filtro Extra)",
        ],
        index=0,
    )

    if st.button("🔄 Atualizar Dados Agora", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# Carrega todas as métricas
m = carregar_metricas_torre_logistica(data_ref.isoformat(), filtro_lpn_modo, modo_exp)

# ==============================================================================
# 5. FAIXA SUPERIOR (HEADER + 3 CARDS GLOBAIS)
# ==============================================================================
st.markdown(
    f"""
<div class="top-bar-container">
    <div class="top-bar-title-group">
        <div class="top-bar-title">TORRE DE CONTROLE LOGÍSTICO</div>
        <div class="top-bar-subtitle">MONITORAMENTO OPERACIONAL EM TEMPO REAL • WMS & FULL</div>
    </div>
    <div class="top-kpis-wrapper">
        <div class="top-kpi-pill">
            <div class="top-kpi-label">Acuracidade Estoque</div>
            <div class="top-kpi-val">{fmt_pct(m['acuracidade_estoque'], 2)}</div>
        </div>
        <div class="top-kpi-pill">
            <div class="top-kpi-label">Valor do Estoque</div>
            <div class="top-kpi-val">{fmt_moeda(m['valor_estoque'])}</div>
        </div>
        <div class="top-kpi-pill">
            <div class="top-kpi-label">Ocupação Pulmão</div>
            <div class="top-kpi-val">{fmt_pct(m['ocupacao_pulmao'], 2)}</div>
        </div>
    </div>
</div>
""",
    unsafe_allow_html=True,
)


def gerar_html_tabela_full(df: pd.DataFrame) -> str:
    if df is None or df.empty:
        linhas_html = f"<tr><td colspan='4' style='text-align:center; color:{NOC_TITLE}; padding:14px;'>Sem registros no período</td></tr>"
    else:
        linhas = []
        for _, r in df.iterrows():
            ped_f = str(r.get("Pedido", "-")) if pd.notna(r.get("Pedido")) else "-"
            mkt_f = str(r.get("Marketplace", "-")) if pd.notna(r.get("Marketplace")) else "-"
            sep_f = fmt_pct(r.get("Separação", 0), 1)
            dt_c = str(r.get("Data de Coleta", "-")) if pd.notna(r.get("Data de Coleta")) else "-"
            linhas.append(
                f"<tr>"
                f"<td style='white-space:nowrap;'>{ped_f}</td>"
                f"<td>{mkt_f}</td>"
                f"<td class='num' style='white-space:nowrap;'>{sep_f}</td>"
                f"<td style='white-space:nowrap; text-align:center;'>{dt_c}</td>"
                f"</tr>"
            )
        linhas_html = "".join(linhas)

    return (
        f'<div class="pbi-table-box">'
        f'<table class="pbi-table" style="font-size:0.78rem;">'
        f'<thead><tr>'
        f'<th>Pedido</th>'
        f'<th>Marketplace</th>'
        f'<th class="num">Separação</th>'
        f'<th style="text-align:center;">Data de Coleta</th>'
        f'</tr></thead>'
        f'<tbody>{linhas_html}</tbody>'
        f'</table>'
        f'</div>'
    )


def gerar_html_tabela(df: pd.DataFrame, col_left: str, col_right: str) -> str:
    if df is None or df.empty:
        linhas_html = f"<tr><td colspan='2' style='text-align:center; color:{NOC_TITLE}; padding:14px;'>Sem registros no período</td></tr>"
    else:
        linhas = []
        for _, r in df.iterrows():
            nome_m = str(r[col_left]) if pd.notna(r[col_left]) else "-"
            val_m = fmt_int(r[col_right])
            linhas.append(f"<tr><td>{nome_m}</td><td class='num'>{val_m}</td></tr>")
        linhas_html = "".join(linhas)

    return (
        f'<div class="pbi-table-box">'
        f'<table class="pbi-table">'
        f'<thead><tr><th>{col_left}</th><th class="num">{col_right}</th></tr></thead>'
        f'<tbody>{linhas_html}</tbody>'
        f'</table>'
        f'</div>'
    )


# ==============================================================================
# 6. AS 4 COLUNAS OPERACIONAIS (RECEBIMENTO | ESTOQUE | EXPEDIÇÃO | FULL)
# ==============================================================================
col_rec, col_est, col_exp, col_full = st.columns(4, gap="medium")

# ------------------------------------------------------------------------------
# COLUNA 1: RECEBIMENTO
# ------------------------------------------------------------------------------
with col_rec:
    txt_rec_dem = fmt_int(m["receb_demanda"]) if m["receb_demanda"] > 0 else "--"
    txt_rec_vol = fmt_int(m["receb_volumes"]) if m["receb_volumes"] > 0 else "--"
    txt_rec_pal = fmt_int(m["receb_paletes"]) if m["receb_paletes"] > 0 else "--"
    st.markdown(
        f"""
    <div class="op-col-panel" style="border-top: 3px solid {COLOR_RECEBIMENTO};">
        <div class="op-col-header" style="color: {COLOR_RECEBIMENTO};">RECEBIMENTO</div>
        <div class="noc-card" style="min-height: 250px;">
            <div class="noc-card-label">Demanda</div>
            <div class="noc-card-value" style="margin: 24px 0;">{txt_rec_dem}</div>
            <div class="noc-card-sub">Finalizado: {fmt_pct(m['receb_finalizado_pct'], 0)}</div>
        </div>
        <div class="noc-card" style="min-height: 155px;">
            <div class="noc-card-label">Volumes</div>
            <div class="noc-card-value">{txt_rec_vol}</div>
        </div>
        <div class="noc-card" style="min-height: 155px;">
            <div class="noc-card-label">Paletes</div>
            <div class="noc-card-value">{txt_rec_pal}</div>
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

# ------------------------------------------------------------------------------
# COLUNA 2: ESTOQUE
# ------------------------------------------------------------------------------
with col_est:
    st.markdown(
        f"""
    <div class="op-col-panel" style="border-top: 3px solid {COLOR_ESTOQUE};">
        <div class="op-col-header" style="color: {COLOR_ESTOQUE};">ESTOQUE</div>
        <div class="noc-card" style="min-height: 185px;">
            <div class="noc-card-label">Demanda Armazenamento</div>
            <div class="noc-card-value" style="margin-top: 14px;">{fmt_int(m['est_demanda_armazenamento'])}</div>
        </div>
        <div class="noc-card" style="min-height: 118px;">
            <div class="noc-card-label">Reabastecimentos</div>
            <div class="noc-card-value">{fmt_int(m['est_reabastecimentos'])}</div>
        </div>
        <div class="noc-card" style="min-height: 118px;">
            <div class="noc-card-label">Auditorias</div>
            <div class="noc-card-value">{fmt_int(m['est_auditorias'])}</div>
        </div>
        <div class="noc-card" style="min-height: 125px;">
            <div class="noc-card-label">Resultado Contagem Cíclica</div>
            <div class="noc-card-value">{fmt_pct(m['resultado_ciclica'], 2)}</div>
        </div>
        <div class="noc-card" style="min-height: 125px;">
            <div class="noc-card-label">Progresso Ultima Contagem Cíclica</div>
            <div class="noc-card-value">{fmt_pct(m['progresso_ciclica'], 2)}</div>
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

# ------------------------------------------------------------------------------
# COLUNA 3: EXPEDIÇÃO
# ------------------------------------------------------------------------------
with col_exp:
    html_tab_exp = gerar_html_tabela(m["exp_tabela_mkt"], "Marketplace", "Pedidos")
    precarga_d1 = int(m.get("exp_precarga_d1", 0))
    html_precarga = (
        f'<div style="color: {NOC_TITLE}; font-size: 0.76rem; margin-top: 8px;">📦 Pré-carga D+1 (pós 16h): <b>+{fmt_int(precarga_d1)} ped</b></div>'
        if precarga_d1 > 0
        else ""
    )
    st.markdown(
        f'<div class="op-col-panel" style="border-top: 3px solid {COLOR_EXPEDICAO}; border-color: {COLOR_EXPEDICAO}44;">'
        f'<div class="op-col-header" style="color: {COLOR_EXPEDICAO}; border-top: 3px solid {COLOR_EXPEDICAO}; margin-top: -3px;">EXPEDIÇÃO</div>'
        f'<div class="noc-card" style="min-height: 250px; border-color: {COLOR_EXPEDICAO}66;">'
        f'<div class="noc-card-label">Pedidos</div>'
        f'<div class="noc-card-value" style="margin: 18px 0;">{fmt_int(m["exp_pedidos"])}</div>'
        f'<div class="noc-card-sub">Finalizados : {fmt_pct(m["exp_finalizados_pct"], 2)}</div>'
        f'<div class="noc-card-sub2">Restantes : {fmt_int(m["exp_restantes"])}</div>'
        f'{html_precarga}'
        f'</div>'
        f'<div class="noc-card" style="min-height: 118px; border-color: {COLOR_EXPEDICAO}66;">'
        f'<div class="noc-card-label">Itens</div>'
        f'<div class="noc-card-value">{fmt_int(m["exp_itens"])}</div>'
        f'</div>'
        f'{html_tab_exp}'
        f'</div>',
        unsafe_allow_html=True,
    )

# ------------------------------------------------------------------------------
# COLUNA 4: FULL
# ------------------------------------------------------------------------------
with col_full:
    html_tab_full = gerar_html_tabela_full(m["full_tabela_mkt"])
    st.markdown(
        f'<div class="op-col-panel" style="border-top: 3px solid {COLOR_FULL};">'
        f'<div class="op-col-header" style="color: {COLOR_FULL};">FULL</div>'
        f'<div class="noc-card" style="min-height: 250px; border-color: {COLOR_FULL}88;">'
        f'<div class="noc-card-label">Demanda</div>'
        f'<div class="noc-card-value" style="margin: 18px 0;">{fmt_int(m["full_demanda"])}</div>'
        f'<div class="noc-card-sub">Finalizado : {fmt_pct(m["full_finalizado_pct"], 2)}</div>'
        f'<div class="noc-card-sub2">Restantes : {fmt_int(m["full_restantes"])}</div>'
        f'</div>'
        f'{html_tab_full}'
        f'</div>',
        unsafe_allow_html=True,
    )
