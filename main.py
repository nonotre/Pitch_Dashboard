# app.py - Dashboard de Análise de Subestações de Energia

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
                    # Densidade típica: residencial 1-10%, comercial 2-15%, industrial 5-20%
                    mmgd_residencial = area_residencial * np.random.uniform(0.01, 0.10)
                    mmgd_comercial = area_comercial * np.random.uniform(0.02, 0.15)
                    mmgd_industrial = area_industrial * np.random.uniform(0.05, 0.20)
                    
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
    """Calcula densidade de penetração MMGD"""
    df = df.copy()
    
    df["densidade_residencial"] = (df["mmgd_residencial"] / df["area_residencial"]) * 100
    df["densidade_comercial"] = (df["mmgd_comercial"] / df["area_comercial"]) * 100
    df["densidade_industrial"] = (df["mmgd_industrial"] / df["area_industrial"]) * 100
    
    return df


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
def exibir_perfil_demanda_total(df_bairro):
    """Exibe o perfil de demanda total do bairro"""
    
    totais = {
        "Residencial": df_bairro["area_residencial"].sum(),
        "Comercial": df_bairro["area_comercial"].sum(),
        "Industrial": df_bairro["area_industrial"].sum(),
        "Iluminação Pública": df_bairro["area_iluminacao"].sum()
    }
    
    total_geral = sum(totais.values())
    
    percentuais = {k: (v / total_geral) * 100 for k, v in totais.items()}
    
    # Gráfico de pizza
    fig = px.pie(
        values=list(percentuais.values()),
        names=list(percentuais.keys()),
        title="Distribuição do Perfil de Demanda - Total do Bairro",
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


def exibir_perfil_demanda_subestacoes(df_bairro):
    """Exibe o perfil de demanda por subestação"""
    
    df = calcular_perfil_demanda(df_bairro)
    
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


def exibir_mmgd_total(df_bairro):
    """Exibe métricas totais de MMGD do bairro"""
    
    totais = {
        "mmgd_total": df_bairro["mmgd_total"].sum(),
        "num_paineis": df_bairro["num_paineis"].sum(),
        "mmgd_residencial": df_bairro["mmgd_residencial"].sum(),
        "mmgd_comercial": df_bairro["mmgd_comercial"].sum(),
        "mmgd_industrial": df_bairro["mmgd_industrial"].sum(),
        "area_residencial": df_bairro["area_residencial"].sum(),
        "area_comercial": df_bairro["area_comercial"].sum(),
        "area_industrial": df_bairro["area_industrial"].sum()
    }
    
    # Densidades totais do bairro
    densidade_res = (totais["mmgd_residencial"] / totais["area_residencial"]) * 100
    densidade_com = (totais["mmgd_comercial"] / totais["area_comercial"]) * 100
    densidade_ind = (totais["mmgd_industrial"] / totais["area_industrial"]) * 100
    
    # Métricas principais
    st.subheader("📈 Métricas Gerais do Bairro")
    
    col1, col2 = st.columns(2)
    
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
    
    st.divider()
    
    # Densidades
    st.subheader("📊 Densidade de Penetração MMGD")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            label="🏠 Densidade Residencial",
            value=f"{densidade_res:.2f}%",
            help="Área de painéis solares / Área residencial total"
        )
    
    with col2:
        st.metric(
            label="🏪 Densidade Comercial",
            value=f"{densidade_com:.2f}%",
            help="Área de painéis solares / Área comercial total"
        )
    
    with col3:
        st.metric(
            label="🏭 Densidade Industrial",
            value=f"{densidade_ind:.2f}%",
            help="Área de painéis solares / Área industrial total"
        )
    
    # Gráfico de barras para densidades
    fig = go.Figure()
    
    categorias = ["Residencial", "Comercial", "Industrial"]
    densidades = [densidade_res, densidade_com, densidade_ind]
    cores = ["#66c2a5", "#fc8d62", "#8da0cb"]
    
    fig.add_trace(go.Bar(
        x=categorias,
        y=densidades,
        marker_color=cores,
        text=[f"{d:.2f}%" for d in densidades],
        textposition="outside"
    ))
    
    fig.update_layout(
        title="Densidade de Penetração MMGD por Segmento - Total do Bairro",
        yaxis_title="Densidade (%)",
        xaxis_title="Segmento",
        showlegend=False
    )
    
    st.plotly_chart(fig, use_container_width=True)


def exibir_mmgd_subestacoes(df_bairro):
    """Exibe métricas de MMGD por subestação"""
    
    df = calcular_densidade_mmgd(df_bairro)
    
    # Gráfico de área total e número de painéis
    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=("Área de MMGD por Subestação (m²)", "Número de Painéis por Subestação")
    )
    
    fig.add_trace(
        go.Bar(
            x=df["subestacao"],
            y=df["mmgd_total"],
            marker_color="#2ecc71",
            name="Área MMGD"
        ),
        row=1, col=1
    )
    
    fig.add_trace(
        go.Bar(
            x=df["subestacao"],
            y=df["num_paineis"],
            marker_color="#3498db",
            name="Nº Painéis"
        ),
        row=1, col=2
    )
    
    fig.update_layout(
        showlegend=False,
        height=400
    )
    fig.update_xaxes(tickangle=-45)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Gráfico de densidades por subestação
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
    
    fig2 = px.bar(
        df_densidade,
        x="subestacao",
        y="densidade",
        color="tipo",
        title="Densidade de Penetração MMGD por Subestação",
        labels={"densidade": "Densidade (%)", "subestacao": "Subestação", "tipo": "Segmento"},
        color_discrete_sequence=["#66c2a5", "#fc8d62", "#8da0cb"],
        barmode="group"
    )
    
    fig2.update_layout(
        xaxis_tickangle=-45,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    
    st.plotly_chart(fig2, use_container_width=True)
    
    # Tabela detalhada
    with st.expander("📊 Ver tabela detalhada de MMGD"):
        df_tabela = df[[
            "subestacao", "mmgd_total", "num_paineis",
            "densidade_residencial", "densidade_comercial", "densidade_industrial"
        ]].copy()
        
        df_tabela.columns = [
            "Subestação", "Área MMGD (m²)", "Nº Painéis",
            "Densidade Res. (%)", "Densidade Com. (%)", "Densidade Ind. (%)"
        ]
        
        st.dataframe(
            df_tabela.style.format({
                "Área MMGD (m²)": "{:,.0f}",
                "Nº Painéis": "{:,.0f}",
                "Densidade Res. (%)": "{:.2f}",
                "Densidade Com. (%)": "{:.2f}",
                "Densidade Ind. (%)": "{:.2f}"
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
    st.markdown("**Protótipo** - Análise de Perfil de Demanda e Penetração de MMGD")
    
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
    
    # Info do sidebar
    st.sidebar.divider()
    st.sidebar.info(f"📍 **Localização selecionada:**\n\n"
                    f"- {regiao_selecionada}\n"
                    f"- {municipio_selecionado}\n"
                    f"- {bairro_selecionado}\n\n"
                    f"**Subestações:** {len(df_bairro)}")
    
    # ========== CONTEÚDO PRINCIPAL ==========
    
    # Abas para os dois módulos
    tab1, tab2 = st.tabs(["📊 Perfil de Demanda", "☀️ Penetração de MMGD"])
    
    # ========== ABA 1: PERFIL DE DEMANDA ==========
    with tab1:
        st.header(f"Perfil de Demanda - {bairro_selecionado}")
        st.markdown(f"Análise da composição de área (m²) das subestações do bairro **{bairro_selecionado}**, "
                    f"município de **{municipio_selecionado}**.")
        
        st.divider()
        
        # Total do bairro
        st.subheader("🏘️ Visão Geral do Bairro")
        exibir_perfil_demanda_total(df_bairro)
        
        st.divider()
        
        # Por subestação
        st.subheader("🔌 Detalhamento por Subestação")
        exibir_perfil_demanda_subestacoes(df_bairro)
    
    # ========== ABA 2: PENETRAÇÃO MMGD ==========
    with tab2:
        st.header(f"Penetração de MMGD - {bairro_selecionado}")
        st.markdown(f"Análise da Micro e Minigeração Distribuída nas subestações do bairro **{bairro_selecionado}**, "
                    f"município de **{municipio_selecionado}**.")
        
        st.divider()
        
        # Total do bairro
        exibir_mmgd_total(df_bairro)
        
        st.divider()
        
        # Por subestação
        st.subheader("🔌 Detalhamento por Subestação")
        exibir_mmgd_subestacoes(df_bairro)
    
    # ========== RODAPÉ ==========
    st.divider()
    st.markdown(
        """
        <div style='text-align: center; color: gray; font-size: 12px;'>
        Dashboard Protótipo - Dados Simulados | Desenvolvido com Streamlit
        </div>
        """,
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()