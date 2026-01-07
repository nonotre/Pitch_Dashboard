# app.py - Dashboard de Análise de Subestações de Energia (v2.1)

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ============================================
# CONFIGURAÇÃO DA PÁGINA
# ============================================
st.set_page_config(
    page_title="Dashboard de Subestações",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================
# CONSTANTES E THRESHOLDS
# ============================================
THRESHOLD_RELEVANCIA_MMGD = 25.0  # %
THRESHOLD_DENSIDADE_BAIXA = 25.0  # %
THRESHOLD_DENSIDADE_MEDIA = 50.0  # %

# ============================================
# GERAÇÃO DE DADOS SIMULADOS
# ============================================
@st.cache_data
def gerar_dados_simulados():
    """Gera dados fictícios para o protótipo"""
    
    np.random.seed(42)
    
    # Estrutura hierárquica
    estrutura = {
        "RM Grande Vitória": {
            "Vitória": ["Centro", "Jardim da Penha", "Praia do Canto", "Goiabeiras"],
            "Vila Velha": ["Itapuã", "Praia da Costa", "Coqueiral de Itaparica"],
            "Serra": ["Laranjeiras", "Carapina", "Jacaraípe"],
            "Cariacica": ["Campo Grande", "Itacibá", "Nova Rosa da Penha"]
        },
        "RM Belo Horizonte": {
            "Belo Horizonte": ["Savassi", "Pampulha", "Centro", "Buritis"],
            "Contagem": ["Industrial", "Sede", "Eldorado"],
            "Betim": ["Centro", "PTB", "Amazonas"]
        },
        "RM São Paulo": {
            "São Paulo": ["Pinheiros", "Moema", "Vila Mariana", "Santana", "Lapa"],
            "Guarulhos": ["Centro", "Taboão", "Bonsucesso"],
            "Osasco": ["Centro", "Industrial", "Presidente Altino"]
        }
    }
    
    dados = []
    
    for regiao, municipios in estrutura.items():
        for municipio, bairros in municipios.items():
            for bairro in bairros:
                # Gera 3 a 6 subestações por bairro
                num_subestacoes = np.random.randint(3, 7)
                
                for i in range(num_subestacoes):
                    subestacao = f"SE-{bairro[:3].upper()}-{i+1:03d}"
                    
                    # Áreas por tipo (m²) - Perfil de Demanda
                    area_residencial = np.random.uniform(50000, 500000)
                    area_comercial = np.random.uniform(10000, 200000)
                    area_industrial = np.random.uniform(5000, 150000)
                    area_iluminacao = np.random.uniform(2000, 50000)
                    
                    # MMGD - Área de painéis por tipo (m²)
                    # Variando densidades para ter exemplos de baixa, média e alta
                    mmgd_residencial = area_residencial * np.random.uniform(0.05, 0.60)
                    mmgd_comercial = area_comercial * np.random.uniform(0.05, 0.55)
                    mmgd_industrial = area_industrial * np.random.uniform(0.10, 0.65)
                    
                    mmgd_total = mmgd_residencial + mmgd_comercial + mmgd_industrial
                    
                    # Número de painéis (assumindo ~2m² por painel)
                    num_paineis = int(mmgd_total / 2)
                    
                    dados.append({
                        "regiao_metropolitana": regiao,
                        "municipio": municipio,
                        "bairro": bairro,
                        "subestacao": subestacao,
                        # Áreas por tipo
                        "area_residencial": area_residencial,
                        "area_comercial": area_comercial,
                        "area_industrial": area_industrial,
                        "area_iluminacao": area_iluminacao,
                        # MMGD por tipo
                        "mmgd_residencial": mmgd_residencial,
                        "mmgd_comercial": mmgd_comercial,
                        "mmgd_industrial": mmgd_industrial,
                        "mmgd_total": mmgd_total,
                        "num_paineis": num_paineis
                    })
    
    return pd.DataFrame(dados)


# ============================================
# FUNÇÕES AUXILIARES
# ============================================
def calcular_perfil_demanda(df):
    """Calcula percentuais do perfil de demanda"""
    df = df.copy()
    
    df["area_total"] = (
        df["area_residencial"] + 
        df["area_comercial"] + 
        df["area_industrial"] + 
        df["area_iluminacao"]
    )
    
    df["pct_residencial"] = (df["area_residencial"] / df["area_total"]) * 100
    df["pct_comercial"] = (df["area_comercial"] / df["area_total"]) * 100
    df["pct_industrial"] = (df["area_industrial"] / df["area_total"]) * 100
    df["pct_iluminacao"] = (df["area_iluminacao"] / df["area_total"]) * 100
    
    return df


def calcular_densidade_mmgd(df):
    """Calcula densidade de representação MMGD"""
    df = df.copy()
    
    df["densidade_residencial"] = (df["mmgd_residencial"] / df["area_residencial"]) * 100
    df["densidade_comercial"] = (df["mmgd_comercial"] / df["area_comercial"]) * 100
    df["densidade_industrial"] = (df["mmgd_industrial"] / df["area_industrial"]) * 100
    
    return df


def calcular_taxa_cobertura(df):
    """Calcula a taxa de cobertura MMGD (área MMGD / área total)"""
    area_total = (
        df["area_residencial"].sum() + 
        df["area_comercial"].sum() + 
        df["area_industrial"].sum() + 
        df["area_iluminacao"].sum()
    )
    mmgd_total = df["mmgd_total"].sum()
    
    if area_total > 0:
        return (mmgd_total / area_total) * 100
    return 0.0


def classificar_densidade(valor):
    """Classifica a densidade em Baixa, Média ou Alta"""
    if valor < THRESHOLD_DENSIDADE_BAIXA:
        return "Baixa", "🔵", "#3498db"
    elif valor < THRESHOLD_DENSIDADE_MEDIA:
        return "Média", "🟡", "#f39c12"
    else:
        return "Alta", "🟢", "#27ae60"


def verificar_relevancia_mmgd(taxa_cobertura):
    """Verifica se a presença de MMGD é relevante"""
    return taxa_cobertura >= THRESHOLD_RELEVANCIA_MMGD


def formatar_numero(valor, decimais=2, sufixo=""):
    """Formata números grandes de forma legível"""
    if valor >= 1_000_000:
        return f"{valor/1_000_000:.{decimais}f}M{sufixo}"
    elif valor >= 1_000:
        return f"{valor/1_000:.{decimais}f}K{sufixo}"
    else:
        return f"{valor:.{decimais}f}{sufixo}"


# ============================================
# COMPONENTES DE VISUALIZAÇÃO
# ============================================
def exibir_perfil_demanda_total(df_filtrado):
    """Exibe o perfil de demanda total da seleção"""
    
    totais = {
        "Residencial": df_filtrado["area_residencial"].sum(),
        "Comercial": df_filtrado["area_comercial"].sum(),
        "Industrial": df_filtrado["area_industrial"].sum(),
        "Iluminação Pública": df_filtrado["area_iluminacao"].sum()
    }
    
    total_geral = sum(totais.values())
    
    percentuais = {k: (v / total_geral) * 100 for k, v in totais.items()}
    
    # Gráfico de pizza
    fig = px.pie(
        values=list(percentuais.values()),
        names=list(percentuais.keys()),
        title="Distribuição do Perfil de Demanda - Total da Seleção",
        color_discrete_sequence=px.colors.qualitative.Set2,
        hole=0.4
    )
    
    fig.update_traces(
        textposition='outside',
        textinfo='percent+label',
        textfont_size=12
    )
    
    fig.update_layout(
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Cards com métricas
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="🏠 Residencial",
            value=f"{percentuais['Residencial']:.1f}%",
            delta=formatar_numero(totais['Residencial'], sufixo=" m²")
        )
    
    with col2:
        st.metric(
            label="🏪 Comercial",
            value=f"{percentuais['Comercial']:.1f}%",
            delta=formatar_numero(totais['Comercial'], sufixo=" m²")
        )
    
    with col3:
        st.metric(
            label="🏭 Industrial",
            value=f"{percentuais['Industrial']:.1f}%",
            delta=formatar_numero(totais['Industrial'], sufixo=" m²")
        )
    
    with col4:
        st.metric(
            label="💡 Iluminação Pública",
            value=f"{percentuais['Iluminação Pública']:.1f}%",
            delta=formatar_numero(totais['Iluminação Pública'], sufixo=" m²")
        )


def exibir_perfil_demanda_subestacoes(df_filtrado):
    """Exibe o perfil de demanda por subestação"""
    
    df = calcular_perfil_demanda(df_filtrado)
    
    # Preparar dados para gráfico de barras empilhadas
    df_plot = df[["subestacao", "pct_residencial", "pct_comercial", "pct_industrial", "pct_iluminacao"]].copy()
    df_plot = df_plot.melt(
        id_vars=["subestacao"],
        value_vars=["pct_residencial", "pct_comercial", "pct_industrial", "pct_iluminacao"],
        var_name="tipo",
        value_name="percentual"
    )
    
    # Renomear tipos
    tipo_map = {
        "pct_residencial": "Residencial",
        "pct_comercial": "Comercial",
        "pct_industrial": "Industrial",
        "pct_iluminacao": "Iluminação Pública"
    }
    df_plot["tipo"] = df_plot["tipo"].map(tipo_map)
    
    fig = px.bar(
        df_plot,
        x="subestacao",
        y="percentual",
        color="tipo",
        title="Perfil de Demanda por Subestação",
        labels={"percentual": "Percentual (%)", "subestacao": "Subestação", "tipo": "Tipo"},
        color_discrete_sequence=px.colors.qualitative.Set2,
        barmode="stack"
    )
    
    fig.update_layout(
        xaxis_tickangle=-45,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Tabela detalhada
    with st.expander("📊 Ver tabela detalhada"):
        df_tabela = df[["subestacao", "area_residencial", "area_comercial", "area_industrial", "area_iluminacao", "area_total"]].copy()
        df_tabela.columns = ["Subestação", "Residencial (m²)", "Comercial (m²)", "Industrial (m²)", "Iluminação (m²)", "Total (m²)"]
        
        st.dataframe(
            df_tabela.style.format({
                "Residencial (m²)": "{:,.0f}",
                "Comercial (m²)": "{:,.0f}",
                "Industrial (m²)": "{:,.0f}",
                "Iluminação (m²)": "{:,.0f}",
                "Total (m²)": "{:,.0f}"
            }),
            use_container_width=True,
            hide_index=True
        )


def exibir_indicador_relevancia(taxa_cobertura):
    """Exibe o indicador de relevância de MMGD"""
    
    relevante = verificar_relevancia_mmgd(taxa_cobertura)
    
    if relevante:
        st.success(
            f"✅ **Presença de MMGD Relevante**\n\n"
            f"Taxa de cobertura: **{taxa_cobertura:.2f}%** (≥ {THRESHOLD_RELEVANCIA_MMGD}%)"
        )
    else:
        st.warning(
            f"⚠️ **Presença de MMGD Não Relevante**\n\n"
            f"Taxa de cobertura: **{taxa_cobertura:.2f}%** (< {THRESHOLD_RELEVANCIA_MMGD}%)"
        )


def exibir_densidade_com_classificacao(densidade, categoria, col):
    """Exibe uma densidade com sua classificação"""
    
    classificacao, emoji, cor = classificar_densidade(densidade)
    
    with col:
        st.metric(
            label=f"{categoria}",
            value=f"{densidade:.2f}%"
        )
        
        # Badge de classificação
        st.markdown(
            f"""
            <div style="
                background-color: {cor}20;
                border: 2px solid {cor};
                border-radius: 10px;
                padding: 8px 12px;
                text-align: center;
                margin-top: -10px;
            ">
                <span style="color: {cor}; font-weight: bold; font-size: 14px;">
                    {emoji} {classificacao}
                </span>
            </div>
            """,
            unsafe_allow_html=True
        )


def exibir_mmgd_total(df_filtrado):
    """Exibe métricas totais de MMGD da seleção"""
    
    totais = {
        "mmgd_total": df_filtrado["mmgd_total"].sum(),
        "num_paineis": df_filtrado["num_paineis"].sum(),
        "mmgd_residencial": df_filtrado["mmgd_residencial"].sum(),
        "mmgd_comercial": df_filtrado["mmgd_comercial"].sum(),
        "mmgd_industrial": df_filtrado["mmgd_industrial"].sum(),
        "area_residencial": df_filtrado["area_residencial"].sum(),
        "area_comercial": df_filtrado["area_comercial"].sum(),
        "area_industrial": df_filtrado["area_industrial"].sum()
    }
    
    # Taxa de cobertura
    taxa_cobertura = calcular_taxa_cobertura(df_filtrado)
    
    # Densidades totais
    densidade_res = (totais["mmgd_residencial"] / totais["area_residencial"]) * 100 if totais["area_residencial"] > 0 else 0
    densidade_com = (totais["mmgd_comercial"] / totais["area_comercial"]) * 100 if totais["area_comercial"] > 0 else 0
    densidade_ind = (totais["mmgd_industrial"] / totais["area_industrial"]) * 100 if totais["area_industrial"] > 0 else 0
    
    # Métricas principais
    st.subheader("📈 Métricas Gerais da Seleção")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            label="☀️ Área Total de MMGD",
            value=formatar_numero(totais["mmgd_total"], sufixo=" m²")
        )
    
    with col2:
        st.metric(
            label="🔲 Número Estimado de Painéis",
            value=f"{totais['num_paineis']:,.0f}"
        )
    
    with col3:
        st.metric(
            label="📊 Taxa de Cobertura MMGD",
            value=f"{taxa_cobertura:.2f}%",
            help="Área de MMGD / Área Total × 100"
        )
    
    st.divider()
    
    # Indicador de Relevância
    st.subheader("🎯 Indicador de Relevância")
    exibir_indicador_relevancia(taxa_cobertura)
    
    st.divider()
    
    # Densidades com classificação
    st.subheader("📊 Densidade de Representação MMGD por Categoria")
    
    st.markdown(
        f"""
        **Classificação:**
        🔵 Baixa (< {THRESHOLD_DENSIDADE_BAIXA}%) |
        🟡 Média ({THRESHOLD_DENSIDADE_BAIXA}% - {THRESHOLD_DENSIDADE_MEDIA}%) |
        🟢 Alta (> {THRESHOLD_DENSIDADE_MEDIA}%)
        """
    )
    
    st.markdown("")
    
    col1, col2, col3 = st.columns(3)
    
    exibir_densidade_com_classificacao(densidade_res, "🏠 Residencial", col1)
    exibir_densidade_com_classificacao(densidade_com, "🏪 Comercial", col2)
    exibir_densidade_com_classificacao(densidade_ind, "🏭 Industrial", col3)
    
    st.markdown("")
    
    # Gráfico de barras para densidades
    fig = go.Figure()
    
    categorias = ["Residencial", "Comercial", "Industrial"]
    densidades = [densidade_res, densidade_com, densidade_ind]
    
    # Cores baseadas na classificação
    cores = [classificar_densidade(d)[2] for d in densidades]
    
    fig.add_trace(go.Bar(
        x=categorias,
        y=densidades,
        marker_color=cores,
        text=[f"{d:.2f}%" for d in densidades],
        textposition="outside"
    ))
    
    # Linhas de threshold
    fig.add_hline(
        y=THRESHOLD_DENSIDADE_BAIXA, 
        line_dash="dash", 
        line_color="#3498db",
        annotation_text=f"Limite Baixa ({THRESHOLD_DENSIDADE_BAIXA}%)",
        annotation_position="right"
    )
    
    fig.add_hline(
        y=THRESHOLD_DENSIDADE_MEDIA, 
        line_dash="dash", 
        line_color="#f39c12",
        annotation_text=f"Limite Média ({THRESHOLD_DENSIDADE_MEDIA}%)",
        annotation_position="right"
    )
    
    fig.update_layout(
        title="Densidade de Representação MMGD por Segmento - Total da Seleção",
        yaxis_title="Densidade (%)",
        xaxis_title="Segmento",
        showlegend=False,
        yaxis=dict(range=[0, max(densidades) * 1.2 + 10])
    )
    
    st.plotly_chart(fig, use_container_width=True)


def exibir_mmgd_subestacoes(df_filtrado):
    """Exibe métricas de MMGD por subestação"""
    
    df = calcular_densidade_mmgd(df_filtrado)
    
    # Calcular taxa de cobertura por subestação
    df["area_total"] = (
        df["area_residencial"] + 
        df["area_comercial"] + 
        df["area_industrial"] + 
        df["area_iluminacao"]
    )
    df["taxa_cobertura"] = (df["mmgd_total"] / df["area_total"]) * 100
    
    # Adicionar classificações
    df["class_residencial"] = df["densidade_residencial"].apply(lambda x: classificar_densidade(x)[0])
    df["class_comercial"] = df["densidade_comercial"].apply(lambda x: classificar_densidade(x)[0])
    df["class_industrial"] = df["densidade_industrial"].apply(lambda x: classificar_densidade(x)[0])
    df["relevancia"] = df["taxa_cobertura"].apply(lambda x: "✅ Relevante" if verificar_relevancia_mmgd(x) else "⚠️ Não Relevante")
    
    # Gráfico de área total, número de painéis e taxa de cobertura
    fig = make_subplots(
        rows=1, cols=3,
        subplot_titles=(
            "Área de MMGD por Subestação (m²)", 
            "Número de Painéis por Subestação",
            "Taxa de Cobertura MMGD (%)"
        )
    )
    
    # Gráfico 1: Área MMGD
    fig.add_trace(
        go.Bar(
            x=df["subestacao"],
            y=df["mmgd_total"],
            marker_color="#2ecc71",
            name="Área MMGD",
            text=[formatar_numero(v, sufixo="") for v in df["mmgd_total"]],
            textposition="outside"
        ),
        row=1, col=1
    )
    
    # Gráfico 2: Número de Painéis
    fig.add_trace(
        go.Bar(
            x=df["subestacao"],
            y=df["num_paineis"],
            marker_color="#9b59b6",
            name="Nº Painéis",
            text=[f"{v:,.0f}" for v in df["num_paineis"]],
            textposition="outside"
        ),
        row=1, col=2
    )
    
    # Gráfico 3: Taxa de Cobertura
    cores_cobertura = ["#27ae60" if verificar_relevancia_mmgd(x) else "#e74c3c" for x in df["taxa_cobertura"]]
    
    fig.add_trace(
        go.Bar(
            x=df["subestacao"],
            y=df["taxa_cobertura"],
            marker_color=cores_cobertura,
            name="Taxa Cobertura",
            text=[f"{v:.1f}%" for v in df["taxa_cobertura"]],
            textposition="outside"
        ),
        row=1, col=3
    )
    
    # Linha de threshold de relevância
    fig.add_hline(
        y=THRESHOLD_RELEVANCIA_MMGD, 
        line_dash="dash", 
        line_color="red",
        row=1, col=3
    )
    
    fig.update_layout(
        showlegend=False,
        height=450
    )
    fig.update_xaxes(tickangle=-45)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Gráfico de densidades por subestação com classificação
    df_densidade = df[["subestacao", "densidade_residencial", "densidade_comercial", "densidade_industrial"]].copy()
    df_densidade = df_densidade.melt(
        id_vars=["subestacao"],
        value_vars=["densidade_residencial", "densidade_comercial", "densidade_industrial"],
        var_name="tipo",
        value_name="densidade"
    )
    
    tipo_map = {
        "densidade_residencial": "Residencial",
        "densidade_comercial": "Comercial",
        "densidade_industrial": "Industrial"
    }
    df_densidade["tipo"] = df_densidade["tipo"].map(tipo_map)
    
    # Adicionar classificação
    df_densidade["classificacao"] = df_densidade["densidade"].apply(lambda x: classificar_densidade(x)[0])
    
    fig2 = px.bar(
        df_densidade,
        x="subestacao",
        y="densidade",
        color="tipo",
        title="Densidade de Representação MMGD por Subestação",
        labels={"densidade": "Densidade (%)", "subestacao": "Subestação", "tipo": "Segmento"},
        color_discrete_sequence=["#66c2a5", "#fc8d62", "#8da0cb"],
        barmode="group"
    )
    
    # Linhas de threshold
    fig2.add_hline(
        y=THRESHOLD_DENSIDADE_BAIXA, 
        line_dash="dash", 
        line_color="#3498db",
        annotation_text="Baixa"
    )
    
    fig2.add_hline(
        y=THRESHOLD_DENSIDADE_MEDIA, 
        line_dash="dash", 
        line_color="#f39c12",
        annotation_text="Média"
    )
    
    fig2.update_layout(
        xaxis_tickangle=-45,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    
    st.plotly_chart(fig2, use_container_width=True)
    
    # Tabela detalhada com classificações
    with st.expander("📊 Ver tabela detalhada de MMGD"):
        df_tabela = df[[
            "subestacao", "mmgd_total", "num_paineis", "taxa_cobertura", "relevancia",
            "densidade_residencial", "class_residencial",
            "densidade_comercial", "class_comercial",
            "densidade_industrial", "class_industrial"
        ]].copy()
        
        df_tabela.columns = [
            "Subestação", "Área MMGD (m²)", "Nº Painéis", "Taxa Cobertura (%)", "Relevância",
            "Dens. Res. (%)", "Class. Res.",
            "Dens. Com. (%)", "Class. Com.",
            "Dens. Ind. (%)", "Class. Ind."
        ]
        
        st.dataframe(
            df_tabela.style.format({
                "Área MMGD (m²)": "{:,.0f}",
                "Nº Painéis": "{:,.0f}",
                "Taxa Cobertura (%)": "{:.2f}",
                "Dens. Res. (%)": "{:.2f}",
                "Dens. Com. (%)": "{:.2f}",
                "Dens. Ind. (%)": "{:.2f}"
            }),
            use_container_width=True,
            hide_index=True
        )


# ============================================
# APLICAÇÃO PRINCIPAL
# ============================================
def main():
    # Título principal
    st.title("⚡ Dashboard de Análise de Subestações")
    st.markdown("**Protótipo** - Análise de Perfil de Demanda e Representação de MMGD")
    
    # Carregar dados
    df = gerar_dados_simulados()
    
    # ========== SIDEBAR - FILTROS ==========
    st.sidebar.header("🔍 Filtros de Seleção")
    
    # Seleção de Região Metropolitana
    regioes = sorted(df["regiao_metropolitana"].unique())
    regiao_selecionada = st.sidebar.selectbox(
        "Região Metropolitana",
        options=regioes,
        index=0
    )
    
    # Filtrar municípios da região
    df_regiao = df[df["regiao_metropolitana"] == regiao_selecionada]
    municipios = sorted(df_regiao["municipio"].unique())
    municipio_selecionado = st.sidebar.selectbox(
        "Município",
        options=municipios,
        index=0
    )
    
    # Filtrar bairros do município
    df_municipio = df_regiao[df_regiao["municipio"] == municipio_selecionado]
    bairros = sorted(df_municipio["bairro"].unique())
    bairro_selecionado = st.sidebar.selectbox(
        "Bairro",
        options=bairros,
        index=0
    )
    
    # Filtrar dados do bairro selecionado
    df_bairro = df_municipio[df_municipio["bairro"] == bairro_selecionado]
    
    st.sidebar.divider()
    
    # ========== MULTI-SELEÇÃO DE SUBESTAÇÕES ==========
    st.sidebar.subheader("🔌 Subestações")
    
    subestacoes_disponiveis = sorted(df_bairro["subestacao"].unique())
    
    # Botões de seleção rápida
    col1, col2 = st.sidebar.columns(2)
    with col1:
        selecionar_todas = st.button("Selecionar Todas", use_container_width=True)
    with col2:
        limpar_selecao = st.button("Limpar Seleção", use_container_width=True)
    
    # Definir seleção padrão
    if "subestacoes_selecionadas" not in st.session_state:
        st.session_state.subestacoes_selecionadas = subestacoes_disponiveis
    
    # Atualizar baseado nos botões
    if selecionar_todas:
        st.session_state.subestacoes_selecionadas = subestacoes_disponiveis
    if limpar_selecao:
        st.session_state.subestacoes_selecionadas = []
    
    # Multi-select de subestações
    subestacoes_selecionadas = st.sidebar.multiselect(
        "Selecione as subestações",
        options=subestacoes_disponiveis,
        default=st.session_state.subestacoes_selecionadas if all(s in subestacoes_disponiveis for s in st.session_state.subestacoes_selecionadas) else subestacoes_disponiveis,
        help="Selecione uma ou mais subestações para análise"
    )
    
    # Atualizar session state
    st.session_state.subestacoes_selecionadas = subestacoes_selecionadas
    
    # Filtrar dados pelas subestações selecionadas
    if subestacoes_selecionadas:
        df_filtrado = df_bairro[df_bairro["subestacao"].isin(subestacoes_selecionadas)]
    else:
        df_filtrado = pd.DataFrame()  # DataFrame vazio se nenhuma seleção
    
    # Info do sidebar
    st.sidebar.divider()
    st.sidebar.info(
        f"📍 **Localização selecionada:**\n\n"
        f"- {regiao_selecionada}\n"
        f"- {municipio_selecionado}\n"
        f"- {bairro_selecionado}\n\n"
        f"**Subestações:** {len(subestacoes_selecionadas)} de {len(subestacoes_disponiveis)}"
    )
    
    # Legenda de classificação no sidebar
    st.sidebar.divider()
    st.sidebar.markdown("**📏 Classificação de Densidade:**")
    st.sidebar.markdown(f"- 🔵 Baixa: < {THRESHOLD_DENSIDADE_BAIXA}%")
    st.sidebar.markdown(f"- 🟡 Média: {THRESHOLD_DENSIDADE_BAIXA}% - {THRESHOLD_DENSIDADE_MEDIA}%")
    st.sidebar.markdown(f"- 🟢 Alta: > {THRESHOLD_DENSIDADE_MEDIA}%")
    st.sidebar.markdown(f"\n**🎯 Relevância MMGD:** ≥ {THRESHOLD_RELEVANCIA_MMGD}%")
    
    # ========== CONTEÚDO PRINCIPAL ==========
    
    # Verificar se há seleção
    if df_filtrado.empty:
        st.warning("⚠️ Selecione pelo menos uma subestação para visualizar os dados.")
        return
    
    # Abas para os dois módulos
    tab1, tab2 = st.tabs(["📊 Perfil de Demanda", "☀️ Representação de MMGD"])
    
    # ========== ABA 1: PERFIL DE DEMANDA ==========
    with tab1:
        st.header(f"Perfil de Demanda - {bairro_selecionado}")
        st.markdown(
            f"Análise da composição de área (m²) de **{len(subestacoes_selecionadas)}** subestação(ões) "
            f"no bairro **{bairro_selecionado}**, município de **{municipio_selecionado}**."
        )
        
        st.divider()
        
        # Total da seleção
        st.subheader("🏘️ Visão Geral da Seleção")
        exibir_perfil_demanda_total(df_filtrado)
        
        st.divider()
        
        # Por subestação
        st.subheader("🔌 Detalhamento por Subestação")
        exibir_perfil_demanda_subestacoes(df_filtrado)
    
    # ========== ABA 2: REPRESENTAÇÃO MMGD ==========
    with tab2:
        st.header(f"Representação de MMGD - {bairro_selecionado}")
        st.markdown(
            f"Análise da Micro e Minigeração Distribuída de **{len(subestacoes_selecionadas)}** subestação(ões) "
            f"no bairro **{bairro_selecionado}**, município de **{municipio_selecionado}**."
        )
        
        st.divider()
        
        # Total da seleção
        exibir_mmgd_total(df_filtrado)
        
        st.divider()
        
        # Por subestação
        st.subheader("🔌 Detalhamento por Subestação")
        exibir_mmgd_subestacoes(df_filtrado)
    
    # ========== RODAPÉ ==========
    st.divider()
    st.markdown(
        """
        <div style='text-align: center; color: gray; font-size: 12px;'>
        Dashboard Protótipo v2.1 - Dados Simulados | Desenvolvido com Streamlit
        </div>
        """,
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()