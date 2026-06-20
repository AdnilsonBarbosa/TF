import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import cv2
import numpy as np
from PIL import Image
import sqlite3
import requests
from datetime import datetime
import json
from pyzbar.pyzbar import decode
import socket

from auth_service import auth_service

# Configuração da página
st.set_page_config(
    page_title="PlastCV - Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS PERSONALIZADO
st.markdown("""
    <style>
        .main-header {
            text-align: center;
            padding: 2rem 1.5rem;
            background: radial-gradient(circle at 30% 20%, #1f5c36, #0e2b18 70%);
            border-radius: 10px;
            margin-bottom: 1.5rem;
        }
        .logo-badge {
            width: 56px;
            height: 56px;
            line-height: 56px;
            margin: 0 auto 0.6rem auto;
            border-radius: 50%;
            background: #1e8a4c;
            border: 2px solid #6fcf97;
            font-size: 1.7rem;
            color: #ffffff;
        }
        .main-header h1 {
            color: #ffffff;
            font-size: 2rem;
            font-weight: 700;
            margin: 0;
            letter-spacing: 0.02em;
        }
        .main-header p {
            color: #9fd6b4;
            font-size: 0.95rem;
            margin-top: 0.4rem;
        }
        .card {
            background: #ffffff;
            padding: 1.25rem;
            border-radius: 8px;
            border: 1px solid #d3e6da;
            border-top: 3px solid #1e8a4c;
            text-align: center;
        }
        .card-value {
            font-size: 1.9rem;
            font-weight: 700;
            color: #1e8a4c;
        }
        .card-label {
            font-size: 0.8rem;
            color: #5b6b61;
            margin-top: 0.4rem;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }
        .success-box {
            background-color: #ffffff;
            border: 1px solid #cfe6d8;
            border-left: 4px solid #1e8a4c;
            padding: 1rem;
            border-radius: 8px;
            margin: 1rem 0;
        }
        .error-box {
            background-color: #ffffff;
            border: 1px solid #e3cccc;
            border-left: 4px solid #a04848;
            padding: 1rem;
            border-radius: 8px;
            margin: 1rem 0;
        }
        .material-tag {
            display: inline-block;
            padding: 0.15rem 0.7rem;
            border-radius: 99px;
            font-size: 0.8rem;
            font-weight: 600;
            color: #ffffff;
        }
        .tag-pet { background-color: #2a6fb5; }
        .tag-aluminio { background-color: #6b7280; }
        .tag-desconhecido { background-color: #a0a0a0; }
        div[data-testid="stCameraInput"],
        div[data-testid="stFileUploader"] {
            background-color: #ffffff;
            border: 1px solid #d3e6da;
            border-radius: 8px;
            padding: 1rem;
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0e2b18, #143820);
        }
        section[data-testid="stSidebar"] * {
            color: #e8f3ec !important;
        }
        /* Menu de navegação */
        section[data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] {
            gap: 0.2rem;
        }
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label {
            width: 100%;
            padding: 0.55rem 0.75rem;
            margin: 0;
            border-radius: 6px;
            transition: background-color 0.15s ease;
        }
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label:hover {
            background-color: rgba(255, 255, 255, 0.1);
        }
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked) {
            background-color: #1e8a4c;
        }
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label > div:first-child {
            display: none;
        }
    </style>
""", unsafe_allow_html=True)

# ==================== BANCO DE DADOS ====================
def init_database():
    """Inicializa o banco de dados SQLite"""
    conn = sqlite3.connect('reciclagem.db')
    c = conn.cursor()
    
    # Tabela de produtos (códigos de barras conhecidos)
    c.execute('''CREATE TABLE IF NOT EXISTS produtos (
        codigo_barras TEXT PRIMARY KEY,
        nome TEXT,
        tipo TEXT,
        material TEXT,
        peso_g REAL,
        data_cadastro TEXT
    )''')
    
    # Tabela de histórico de reciclagem
    c.execute('''CREATE TABLE IF NOT EXISTS reciclagens (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo_barras TEXT,
        tipo TEXT,
        material TEXT,
        peso_kg REAL,
        data_hora TEXT,
        usuario TEXT
    )''')
    
    # Inserir produtos de exemplo se a tabela estiver vazia
    c.execute("SELECT COUNT(*) FROM produtos")
    if c.fetchone()[0] == 0:
        produtos_exemplo = [
            ('7891000311106', 'Coca-Cola', 'Lata', 'Alumínio', 350, datetime.now().isoformat()),
            ('7891000311113', 'Coca-Cola Zero', 'Lata', 'Alumínio', 350, datetime.now().isoformat()),
            ('7894900011517', 'Guaraná Antarctica', 'Lata', 'Alumínio', 350, datetime.now().isoformat()),
            ('7892840426477', 'Água Mineral', 'Garrafa PET', 'PET', 500, datetime.now().isoformat()),
            ('7896003761636', 'Refrigerante', 'Garrafa PET', 'PET', 2000, datetime.now().isoformat()),
            ('7891910000197', 'Suco', 'Garrafa PET', 'PET', 900, datetime.now().isoformat()),
            ('7898953003716', 'Leite', 'Garrafa PET', 'PET', 1000, datetime.now().isoformat()),
            ('7891150002933', 'Cerveja', 'Lata', 'Alumínio', 350, datetime.now().isoformat()),
            ('7896015501149', 'Energético', 'Lata', 'Alumínio', 250, datetime.now().isoformat()),
        ]
        c.executemany("INSERT INTO produtos VALUES (?,?,?,?,?,?)", produtos_exemplo)
    
    conn.commit()
    conn.close()

# ==================== FUNÇÕES DE LEITURA ====================
def ler_codigo_barras_arquivo(imagem):
    """Lê código de barras de uma imagem carregada.
    Fotos reais de garrafas (curvas, com brilho, fora de foco) muitas vezes
    falham na primeira tentativa, por isso tenta variações da imagem antes
    de desistir."""
    try:
        img_array = np.array(imagem)

        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array

        tentativas = [gray]

        # Imagens pequenas/desfocadas costumam decodificar melhor ampliadas
        tentativas.append(cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC))

        # Contraste mais nítido ajuda quando há brilho/reflexo na garrafa
        tentativas.append(cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 5
        ))

        for tentativa in tentativas:
            decoded_objects = decode(tentativa)
            if decoded_objects:
                codigo = decoded_objects[0].data.decode('utf-8')
                tipo = decoded_objects[0].type
                return codigo, tipo

        return None, None

    except Exception as e:
        st.error(f"Erro ao ler código de barras: {str(e)}")
        return None, None

def obter_ip_local():
    """Descobre o IP deste computador na rede local, para abrir a app a partir do telemóvel."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "localhost"

def consultar_produto(codigo_barras):
    """Consulta produto no banco de dados local"""
    conn = sqlite3.connect('reciclagem.db')
    c = conn.cursor()
    
    c.execute("SELECT * FROM produtos WHERE codigo_barras = ?", (codigo_barras,))
    resultado = c.fetchone()
    
    conn.close()
    
    if resultado:
        return {
            'codigo': resultado[0],
            'nome': resultado[1],
            'tipo': resultado[2],
            'material': resultado[3],
            'peso_g': resultado[4]
        }
    return None

def consultar_api_externa(codigo_barras):
    """Consulta API externa (Open Food Facts)"""
    try:
        url = f"https://world.openfoodfacts.org/api/v0/product/{codigo_barras}.json"
        response = requests.get(url, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 1:
                produto = data['product']

                # Determinar tipo baseado no produto
                tipo = "Desconhecido"
                material = "Desconhecido"

                if 'categories' in produto:
                    categorias = produto['categories'].lower()
                    if 'soda' in categorias or 'beer' in categorias or 'energy drink' in categorias:
                        tipo = "Lata"
                        material = "Alumínio"
                    elif 'water' in categorias or 'juice' in categorias or 'milk' in categorias:
                        tipo = "Garrafa PET"
                        material = "PET"

                # Tentar obter peso (a API pode devolver texto não numérico, ex: "1.5 l")
                peso_g = 500
                if 'product_quantity' in produto:
                    try:
                        peso_g = float(produto['product_quantity'])
                    except (TypeError, ValueError):
                        peso_g = 500

                return {
                    'codigo': codigo_barras,
                    'nome': produto.get('product_name', 'Produto Desconhecido'),
                    'tipo': tipo,
                    'material': material,
                    'peso_g': peso_g
                }
    except Exception as e:
        st.warning(f"Erro na consulta externa: {str(e)}")
    
    return None

VALOR_DEVOLUCAO_CVE = 1  # 1 escudo cabo-verdiano devolvido por embalagem reciclada

def registrar_reciclagem(codigo_barras, produto_info, usuario="Usuário"):
    """Registra a reciclagem no histórico"""
    conn = sqlite3.connect('reciclagem.db')
    c = conn.cursor()
    
    peso_kg = produto_info['peso_g'] / 1000
    
    c.execute("""
        INSERT INTO reciclagens (codigo_barras, tipo, material, peso_kg, data_hora, usuario)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        codigo_barras,
        produto_info['tipo'],
        produto_info['material'],
        peso_kg,
        datetime.now().isoformat(),
        usuario
    ))
    
    conn.commit()
    conn.close()
    
    return peso_kg

def calcular_impacto(peso_kg, tipo_material):
    """Calcula o impacto ambiental com base no peso reciclado"""
    fatores = {
        'PET': {'co2': 3.2, 'agua': 7.2, 'energia': 3.6, 'petroleo': 0.45},
        'Alumínio': {'co2': 8.5, 'agua': 15.0, 'energia': 12.0, 'petroleo': 0.8},
        'Desconhecido': {'co2': 2.5, 'agua': 5.0, 'energia': 2.5, 'petroleo': 0.3}
    }
    
    fator = fatores.get(tipo_material, fatores['Desconhecido'])
    
    return {
        'co2_evitado': peso_kg * fator['co2'],
        'agua_economizada': peso_kg * fator['agua'],
        'energia_economizada': peso_kg * fator['energia'],
        'petroleo_nao_usado': peso_kg * fator['petroleo']
    }

def tag_material(material):
    """Etiqueta colorida por material, como nos ecopontos reais (PET azul, alumínio cinzento)."""
    classe = {
        'PET': 'tag-pet',
        'Alumínio': 'tag-aluminio',
    }.get(material, 'tag-desconhecido')
    return f'<span class="material-tag {classe}">{material}</span>'

def processar_codigo_lido(codigo, key_suffix, clear_keys=None):
    """Consulta o produto de um código já obtido (câmera, imagem ou simulação)
    e mostra a UI para registar a reciclagem ou cadastrar o produto."""
    st.success(f"Código detectado: {codigo}")

    produto = consultar_produto(codigo)

    if not produto:
        with st.spinner("Consultando banco de dados externo..."):
            produto = consultar_api_externa(codigo)

    if produto:
        st.markdown(f"""
        <div class="success-box">
            <h3>Produto Identificado!</h3>
            <p><strong>Produto:</strong> {produto['nome']}</p>
            <p><strong>Tipo:</strong> {produto['tipo']} &nbsp; {tag_material(produto['material'])}</p>
            <p><strong>Peso aproximado:</strong> {produto['peso_g']}g</p>
        </div>
        """, unsafe_allow_html=True)

        if st.button("Registrar Reciclagem", type="primary", key=f"registrar_{key_suffix}"):
            peso_kg = registrar_reciclagem(codigo, produto, st.session_state.usuario)
            impacto = calcular_impacto(peso_kg, produto['material'])

            for k in clear_keys or []:
                st.session_state.pop(k, None)

            st.success(f"""
            **Reciclagem registrada com sucesso!**

            **Moeda devolvida:** {VALOR_DEVOLUCAO_CVE}$00 (escudo cabo-verdiano)

            **Impacto gerado:**
            - {impacto['co2_evitado']:.2f} kg de CO₂ evitados
            - {impacto['agua_economizada']:.1f} litros de água economizados
            - {impacto['energia_economizada']:.2f} kWh de energia economizada
            """)
            st.rerun()
    else:
        st.markdown(f"""
        <div class="error-box">
            <h3>Produto não encontrado</h3>
            <p><strong>Código:</strong> {codigo}</p>
            <p>Cadastre o produto manualmente:</p>
        </div>
        """, unsafe_allow_html=True)

        with st.form(f"cadastrar_produto_{key_suffix}"):
            nome = st.text_input("Nome do produto")
            tipo = st.selectbox("Tipo", ["Garrafa PET", "Lata", "Outro"])
            material = st.selectbox("Material", ["PET", "Alumínio", "Desconhecido"])
            peso = st.number_input("Peso (g)", min_value=10, max_value=5000, value=350)

            if st.form_submit_button("Cadastrar e Registrar", type="primary"):
                if nome:
                    novo_produto = {
                        'codigo': codigo,
                        'nome': nome,
                        'tipo': tipo,
                        'material': material,
                        'peso_g': peso
                    }

                    conn = sqlite3.connect('reciclagem.db')
                    c = conn.cursor()
                    c.execute("INSERT INTO produtos VALUES (?,?,?,?,?,?)",
                             (codigo, nome, tipo, material, peso, datetime.now().isoformat()))
                    conn.commit()
                    conn.close()

                    registrar_reciclagem(codigo, novo_produto, st.session_state.usuario)

                    for k in clear_keys or []:
                        st.session_state.pop(k, None)

                    st.success(f"Produto cadastrado e reciclagem registrada! Moeda devolvida: {VALOR_DEVOLUCAO_CVE}$00")
                    st.rerun()
                else:
                    st.error("Por favor, informe o nome do produto")

# ==================== INTERFACE PRINCIPAL ====================

# Inicializar banco de dados
init_database()

# Header
st.markdown("""
<div class="main-header">
    <div class="logo-badge">&#9851;</div>
    <h1>PlastCV</h1>
    <p>Sistema Inteligente de Reciclagem de Plásticos</p>
</div>
""", unsafe_allow_html=True)

# ==================== LOGIN (OTP SIMULADO) ====================
if 'usuario' not in st.session_state:
    st.session_state.usuario = None
if 'telefone_pendente' not in st.session_state:
    st.session_state.telefone_pendente = None

if st.session_state.usuario is None:
    st.markdown("### Identifique-se para começar")
    st.caption("Modo simulação: o código de verificação é mostrado aqui mesmo, em vez de ser enviado por SMS real.")

    if st.session_state.telefone_pendente is None:
        telefone = st.text_input("Número de telemóvel", placeholder="+238 9xx xx xx")
        if st.button("Enviar código", type="primary"):
            if telefone:
                codigo_otp = auth_service.generate_otp(telefone)
                st.session_state.telefone_pendente = telefone
                st.session_state.codigo_otp_simulado = codigo_otp
                st.rerun()
            else:
                st.error("Informe o número de telemóvel")
    else:
        st.success(f"Código enviado para {st.session_state.telefone_pendente}")
        st.code(st.session_state.codigo_otp_simulado, language=None)
        codigo_digitado = st.text_input("Código de verificação", max_chars=6)

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("Confirmar", type="primary"):
                if auth_service.verify_otp(st.session_state.telefone_pendente, codigo_digitado):
                    st.session_state.usuario = st.session_state.telefone_pendente
                    st.session_state.telefone_pendente = None
                    st.rerun()
                else:
                    st.error("Código inválido")
        with col2:
            if st.button("Reenviar código"):
                st.session_state.codigo_otp_simulado = auth_service.generate_otp(st.session_state.telefone_pendente)
                st.rerun()
        with col3:
            if st.button("Trocar número"):
                st.session_state.telefone_pendente = None
                st.rerun()

    st.stop()

# Menu lateral
with st.sidebar:
    st.markdown("## **PlastCV**")
    st.markdown("---")
    
    pagina = st.radio(
        "**Navegação**",
        ["Dashboard", "Escanear Código", "Meu Impacto", "Histórico", "Ranking"],
        index=0
    )
    
    st.markdown("---")
    st.markdown("### **Utilizador**")
    st.info(f"{st.session_state.usuario}")
    if st.button("Sair"):
        st.session_state.usuario = None
        st.rerun()

    # Saldo de moedas do utilizador (estilo máquina de devolução)
    conn = sqlite3.connect('reciclagem.db')
    minhas_embalagens = pd.read_sql_query(
        "SELECT COUNT(*) as n FROM reciclagens WHERE usuario = ?", conn, params=(st.session_state.usuario,)
    )['n'].iloc[0]
    conn.close()

    st.markdown("### **Saldo de moedas**")
    st.metric("Escudos a receber", f"{minhas_embalagens * VALOR_DEVOLUCAO_CVE}$00")

    # Estatísticas rápidas
    conn = sqlite3.connect('reciclagem.db')
    total_reciclado = pd.read_sql_query("SELECT SUM(peso_kg) as total FROM reciclagens", conn)['total'].iloc[0] or 0
    conn.close()

    st.markdown("### **Total Reciclado**")
    st.metric("kg acumulados", f"{total_reciclado:.1f} kg")
    
    st.markdown("---")
    st.caption("**PlastCV** - Reciclagem Inteligente")

# ==================== PÁGINAS ====================

if pagina == "Dashboard":
    st.markdown("## Seu Impacto Ambiental")
    
    conn = sqlite3.connect('reciclagem.db')
    df_reciclagens = pd.read_sql_query("SELECT * FROM reciclagens", conn)
    conn.close()
    
    if not df_reciclagens.empty:
        total_kg = df_reciclagens['peso_kg'].sum()
        
        impactos = {'co2_evitado': 0, 'agua_economizada': 0, 'energia_economizada': 0, 'petroleo_nao_usado': 0}
        for _, row in df_reciclagens.iterrows():
            impacto = calcular_impacto(row['peso_kg'], row['material'])
            for key in impactos:
                impactos[key] += impacto[key]
        
        col1, col2, col3 = st.columns(3)
        col4, col5, col6 = st.columns(3)
        
        with col1:
            st.markdown(f"""
            <div class="card">
                <div class="card-value">{total_kg:.1f} kg</div>
                <div class="card-label">Material Reciclado</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="card">
                <div class="card-value">{impactos['co2_evitado']:.1f} kg</div>
                <div class="card-label">CO₂ Evitado</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="card">
                <div class="card-value">{impactos['agua_economizada']:.0f} L</div>
                <div class="card-label">Água Economizada</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            st.markdown(f"""
            <div class="card">
                <div class="card-value">{impactos['energia_economizada']:.0f} kWh</div>
                <div class="card-label">Energia Economizada</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col5:
            st.markdown(f"""
            <div class="card">
                <div class="card-value">{impactos['petroleo_nao_usado']:.1f}</div>
                <div class="card-label">Petróleo Não Usado (barris)</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col6:
            itens_classificados = len(df_reciclagens[df_reciclagens['material'] != 'Desconhecido'])
            taxa_classificacao = (itens_classificados / len(df_reciclagens) * 100) if len(df_reciclagens) else 0
            st.markdown(f"""
            <div class="card">
                <div class="card-value">{taxa_classificacao:.0f}%</div>
                <div class="card-label">Taxa de Classificação</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Gráfico de reciclagens por tipo
        if not df_reciclagens.empty:
            tipos_count = df_reciclagens['tipo'].value_counts()
            fig = go.Figure(data=[go.Pie(labels=tipos_count.index, values=tipos_count.values)])
            fig.update_layout(title="Distribuição por Tipo")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Ainda não há registros de reciclagem. Use a página 'Escanear Código' para começar!")

elif pagina == "Escanear Código":
    st.markdown("## Escanear Código de Barras")
    st.markdown("Identifique garrafas plásticas e latas através do código de barras")

    tab1, tab2, tab3 = st.tabs(["Usar Câmera", "Carregar Imagem", "Simular Leitura"])

    with tab1:
        st.markdown("### Escanear com Câmera")
        st.caption(
            f"Esta câmara é a do dispositivo onde a página está aberta. Para usar a câmera do telemóvel "
            f"(normalmente bem melhor que a do computador), liga o telemóvel à mesma rede Wi-Fi deste "
            f"computador e abre **http://{obter_ip_local()}:8501** no browser do telemóvel."
        )

        foto = st.camera_input("Aponta o código de barras e tira a foto")

        if foto is not None:
            imagem = Image.open(foto)
            codigo, tipo_cod = ler_codigo_barras_arquivo(imagem)

            if codigo:
                processar_codigo_lido(codigo, "camera")
            else:
                st.error("Não foi possível ler o código de barras. Aproxima mais, melhora a luz, ou usa a aba 'Simular Leitura'.")

    with tab2:
        st.markdown("### Carregar Imagem do Código de Barras")
        uploaded_file = st.file_uploader("Escolha uma imagem", type=['jpg', 'jpeg', 'png'])

        if uploaded_file is not None:
            image = Image.open(uploaded_file)
            st.image(image, caption="Imagem carregada", width=300)

            if st.button("Ler Código", type="primary"):
                with st.spinner("Lendo código de barras..."):
                    codigo, tipo_cod = ler_codigo_barras_arquivo(image)

                    if codigo:
                        processar_codigo_lido(codigo, "upload")
                    else:
                        st.error("Não foi possível ler o código de barras. Tente uma imagem mais nítida ou use a aba 'Simular Leitura'.")

    with tab3:
        st.markdown("### Simular Leitura")
        st.caption("Sem câmera ou foto de um código de barras à mão? Simule a leitura escolhendo um produto do catálogo ou digitando um código diretamente — útil para testar o sistema.")

        conn = sqlite3.connect('reciclagem.db')
        df_produtos = pd.read_sql_query("SELECT * FROM produtos ORDER BY nome", conn)
        conn.close()

        modo_simulacao = st.radio(
            "Como queres simular?",
            ["Escolher produto do catálogo", "Digitar código manualmente"],
            horizontal=True
        )

        codigo_simulado = None
        if modo_simulacao == "Escolher produto do catálogo" and not df_produtos.empty:
            codigo_simulado = st.selectbox(
                "Produto",
                df_produtos['codigo_barras'],
                format_func=lambda cod: f"{df_produtos.loc[df_produtos['codigo_barras'] == cod, 'nome'].iloc[0]} — {cod}"
            )
        else:
            codigo_simulado = st.text_input("Código de barras", placeholder="Ex: 7891000311106")

        if st.button("Simular leitura", type="primary"):
            if codigo_simulado:
                st.session_state.codigo_simulado = codigo_simulado
            else:
                st.error("Escolha ou digite um código de barras")

        if st.session_state.get('codigo_simulado'):
            processar_codigo_lido(st.session_state.codigo_simulado, "sim", clear_keys=["codigo_simulado"])

elif pagina == "Meu Impacto":
    st.markdown("## Seu Impacto Ambiental")
    
    conn = sqlite3.connect('reciclagem.db')
    df = pd.read_sql_query("SELECT * FROM reciclagens", conn)
    conn.close()
    
    if not df.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### Impacto por Tipo de Material")
            impacto_por_material = df.groupby('material').agg({
                'peso_kg': 'sum'
            }).reset_index()
            
            fig = go.Figure(data=[go.Bar(x=impacto_por_material['material'], 
                                        y=impacto_por_material['peso_kg'],
                                        marker_color=['#2c7a4d', '#ff6b6b'])])
            fig.update_layout(title="Kg reciclados por material")
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("### Evolução Temporal")
            df['data'] = pd.to_datetime(df['data_hora'])
            evolucao = df.groupby(df['data'].dt.date)['peso_kg'].sum().reset_index()
            
            fig = go.Figure(data=[go.Scatter(x=evolucao['data'], 
                                           y=evolucao['peso_kg'].cumsum(),
                                           mode='lines+markers',
                                           line=dict(color='#2c7a4d', width=3))])
            fig.update_layout(title="Acumulado de Reciclagem (kg)")
            st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("### Últimas Reciclagens")
        ultimas = df.sort_values('data_hora', ascending=False).head(10)
        st.dataframe(ultimas[['tipo', 'material', 'peso_kg', 'data_hora']])
    else:
        st.info("Ainda não há registros. Escaneie seu primeiro código de barras!")

elif pagina == "Histórico":
    st.markdown("## Histórico Completo")
    
    conn = sqlite3.connect('reciclagem.db')
    df = pd.read_sql_query("SELECT * FROM reciclagens ORDER BY data_hora DESC", conn)
    conn.close()
    
    if not df.empty:
        st.dataframe(df, use_container_width=True)
        
        csv = df.to_csv(index=False)
        st.download_button("Baixar dados (CSV)", csv, "reciclagens.csv", "text/csv")
        
        # Estatísticas
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total de Itens", len(df))
        with col2:
            st.metric("Total Reciclado", f"{df['peso_kg'].sum():.1f} kg")
        with col3:
            st.metric("Média por Item", f"{df['peso_kg'].mean():.2f} kg")
    else:
        st.info("Nenhum registro encontrado")

elif pagina == "Ranking":
    st.markdown("## Ranking de Reciclagem")
    
    conn = sqlite3.connect('reciclagem.db')
    df = pd.read_sql_query("SELECT usuario, SUM(peso_kg) as total_kg, COUNT(*) as total_itens FROM reciclagens GROUP BY usuario ORDER BY total_kg DESC", conn)
    conn.close()
    
    if not df.empty:
        fig = go.Figure(data=[go.Bar(x=df['usuario'], y=df['total_kg'], marker_color='#2c7a4d')])
        fig.update_layout(title="Top Recicladores", xaxis_title="Usuário", yaxis_title="Kg Reciclados")
        st.plotly_chart(fig, use_container_width=True)
        
        st.dataframe(df, use_container_width=True)
        
        # Pódio
        st.markdown("### Pódio")
        if len(df) >= 1:
            st.success(f"**1º lugar:** {df.iloc[0]['usuario']} - {df.iloc[0]['total_kg']:.1f} kg")
        if len(df) >= 2:
            st.info(f"**2º lugar:** {df.iloc[1]['usuario']} - {df.iloc[1]['total_kg']:.1f} kg")
        if len(df) >= 3:
            st.warning(f"**3º lugar:** {df.iloc[2]['usuario']} - {df.iloc[2]['total_kg']:.1f} kg")
    else:
        st.info("Ainda não há participantes no ranking. Seja o primeiro!")