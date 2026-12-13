import json
import os
from datetime import datetime
import pandas as pd
import streamlit as st

# ==========================================================
# SISTEMA DE OFICINA MECÂNICA - EQUIPE 07
# Persistência em arquivos CSV (sem banco de dados)
# ==========================================================

st.set_page_config(
    page_title="Oficina 07 | Gestão de Serviços",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------- VISUAL ----------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

    /* Tipografia preta em todas as áreas do aplicativo */
    html, body, [class*="css"], .stApp, .stApp * {
        font-family: 'DM Sans', sans-serif;
        color: #000000 !important;
    }
    .stApp { background: #f4f6f8; }
    [data-testid="stSidebar"] { background: #e9eef2; }
    [data-testid="stSidebar"] * { color: #000000 !important; }

    .hero {
        background: linear-gradient(120deg, #e7edf1 0%, #dce7eb 65%, #d5e5e3 100%);
        padding: 28px 32px; border-radius: 18px; color: #000000; margin-bottom: 22px;
        box-shadow: 0 10px 28px rgba(16,40,60,.10);
    }
    .hero h1, .hero p, .eyebrow { color: #000000 !important; }
    .hero h1 { font-family: Manrope, sans-serif; font-size: 30px; margin: 0; }
    .hero p { margin: 7px 0 0 0; }
    .eyebrow { text-transform: uppercase; letter-spacing: 2px; font-size: 11px; font-weight: 700; }

    div[data-testid="stMetric"] {
        background: white; padding: 17px 18px; border: 1px solid #e5eaee;
        border-radius: 14px; box-shadow: 0 3px 12px rgba(20,40,60,.04);
    }
    div[data-testid="stMetricLabel"], div[data-testid="stMetricValue"] {
        color: #000000 !important;
    }
    div[data-testid="stMetricValue"] { font-family: Manrope, sans-serif; }
    .section-note { color: #000000 !important; font-size: 14px; margin-top: -8px; }
    .stButton > button[kind="primary"] { background: #b8d8d5; border: 1px solid #8aa9a6; color: #000000 !important; }
    .stButton > button { border-radius: 9px; font-weight: 600; color: #000000 !important; }
    div[data-testid="stForm"] { background: white; padding: 18px; border-radius: 14px; border: 1px solid #e5eaee; }
    h1, h2, h3, h4, h5, h6 { font-family: Manrope, sans-serif; color: #000000 !important; }

    /* Campos, tabelas, seletores, abas e mensagens */
    input, textarea, [data-baseweb="select"], [data-baseweb="input"],
    [data-testid="stDataFrame"], [data-testid="stTable"],
    [data-testid="stTabs"] button, [data-testid="stExpander"] *,
    [data-testid="stAlert"] *, .stCaption, label, p, span, small {
        color: #000000 !important;
    }
    input, textarea, [data-baseweb="select"] > div {
        background-color: #ffffff !important;
    }
    [data-testid="stDataFrame"] * { color: #000000 !important; }
</style>
""", unsafe_allow_html=True)

# ---------------------- ARQUIVOS E DADOS ----------------------
ARQUIVOS = {
    "clientes": "clientes.csv",
    "veiculos": "veiculos.csv",
    "servicos": "servicos.csv",
    "pecas": "pecas.csv",
    "ordens": "ordens_servico.csv",
}

COLUNAS = {
    "clientes": ["id", "nome", "telefone"],
    "veiculos": ["placa", "cliente_id", "modelo", "ano"],
    "servicos": ["id", "nome", "descricao", "preco"],
    "pecas": ["id", "nome", "codigo", "preco", "estoque"],
    "ordens": ["id", "cliente_id", "placa", "descricao", "status", "itens_json",
               "subtotal", "desconto", "total", "pagamento", "data_abertura", "data_conclusao"],
}

def carregar_csv(tipo):
    """Carrega os registros de um arquivo CSV. Se não existir, retorna lista vazia."""
    caminho = ARQUIVOS[tipo]
    if os.path.exists(caminho):
        try:
            df = pd.read_csv(caminho, dtype={"placa": str, "codigo": str})
            df = df.where(pd.notna(df), None)
            return df.to_dict(orient="records")
        except (pd.errors.EmptyDataError, pd.errors.ParserError):
            return []
    return []

def salvar_csv(tipo):
    """Salva a lista atual do session_state no arquivo CSV correspondente."""
    registros = st.session_state[tipo]
    pd.DataFrame(registros, columns=COLUNAS[tipo]).to_csv(ARQUIVOS[tipo], index=False)

def inicializar_dados():
    for tipo in ARQUIVOS:
        if tipo not in st.session_state:
            st.session_state[tipo] = carregar_csv(tipo)

def proximo_id(registros):
    """Gera um identificador numérico simples e único."""
    if not registros:
        return 1
    return max(int(item["id"]) for item in registros) + 1

def moeda(valor):
    return f"R$ {float(valor or 0):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def localizar_cliente(cliente_id):
    for cliente in st.session_state.clientes:
        if str(cliente["id"]) == str(cliente_id):
            return cliente
    return None

def localizar_veiculo(placa):
    for veiculo in st.session_state.veiculos:
        if str(veiculo["placa"]).upper() == str(placa).upper():
            return veiculo
    return None

def calcular_totais(itens, pagamento=""):
    """Soma mão de obra e componentes; aplica 8% somente para pagamento à vista."""
    subtotal = sum(float(item["preco"]) * int(item["quantidade"]) for item in itens)
    desconto = subtotal * 0.08 if pagamento == "À vista" else 0.0
    return round(subtotal, 2), round(desconto, 2), round(subtotal - desconto, 2)

def formatar_itens(itens):
    if not itens:
        return "Nenhum item lançado"
    return " • ".join(
        f'{i["nome"]} ({i["quantidade"]}x)' for i in itens
    )

def atualizar_ordem(ordem):
    subtotal, desconto, total = calcular_totais(ordem["itens"], ordem.get("pagamento", ""))
    ordem["subtotal"] = subtotal
    ordem["desconto"] = desconto
    ordem["total"] = total
    ordem["itens_json"] = json.dumps(ordem["itens"], ensure_ascii=False)
    salvar_csv("ordens")

def carregar_itens_ordem(ordem):
    try:
        return json.loads(ordem.get("itens_json") or "[]")
    except (TypeError, json.JSONDecodeError):
        return []

def titulo(pagina, subtitulo):
    st.markdown(f"""
    <div class="hero">
      <div class="eyebrow">Equipe 07 • Gestão automotiva</div>
      <h1>{pagina}</h1>
      <p>{subtitulo}</p>
    </div>
    """, unsafe_allow_html=True)

inicializar_dados()

# ---------------------- MENU ----------------------
st.sidebar.markdown("## 🔧 OFICINA 07")
st.sidebar.caption("Sistema de gestão de serviços")
pagina = st.sidebar.radio(
    "NAVEGAÇÃO",
    ["Visão geral", "Clientes e veículos", "Serviços e peças", "Ordens de serviço", "Histórico por placa"],
    label_visibility="visible"
)
st.sidebar.divider()
st.sidebar.caption("Projeto final • Lógica de Programação")
st.sidebar.caption("Python + Streamlit + CSV")

# ---------------------- VISÃO GERAL ----------------------
if pagina == "Visão geral":
    titulo("Painel de controle", "Acompanhe o movimento da oficina em um só lugar.")
    ordens = st.session_state.ordens
    concluidas = [o for o in ordens if o["status"] == "Concluída"]
    aguardando = [o for o in ordens if o["status"] == "Aguardando"]
    manutencao = [o for o in ordens if o["status"] == "Em Manutenção"]
    faturamento = sum(float(o.get("total") or 0) for o in concluidas)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Ordens cadastradas", len(ordens))
    c2.metric("Aguardando", len(aguardando))
    c3.metric("Em manutenção", len(manutencao))
    c4.metric("Faturamento líquido", moeda(faturamento))

    st.subheader("Resumo das ordens")
    a, b = st.columns([1, 1])
    with a:
        st.markdown("**Distribuição por status**")
        resumo = pd.DataFrame({
            "Status": ["Aguardando", "Em Manutenção", "Concluída"],
            "Quantidade": [len(aguardando), len(manutencao), len(concluidas)]
        })
        st.bar_chart(resumo.set_index("Status"), height=230)
    with b:
        st.markdown("**Cadastros da oficina**")
        st.metric("Clientes", len(st.session_state.clientes))
        st.metric("Veículos", len(st.session_state.veiculos))
        st.metric("Serviços e peças", len(st.session_state.servicos) + len(st.session_state.pecas))

    st.subheader("Ordens recentes")
    if ordens:
        recentes = sorted(ordens, key=lambda x: x.get("data_abertura", ""), reverse=True)[:8]
        linhas = []
        for o in recentes:
            cliente = localizar_cliente(o["cliente_id"])
            linhas.append({
                "OS": o["id"], "Cliente": cliente["nome"] if cliente else "Cadastro removido",
                "Placa": o["placa"], "Status": o["status"], "Total": moeda(o["total"]),
                "Abertura": o["data_abertura"]
            })
        st.dataframe(pd.DataFrame(linhas), use_container_width=True, hide_index=True)
    else:
        st.info("Ainda não existem ordens de serviço. Comece cadastrando um cliente e seu veículo.")

# ---------------------- CLIENTES E VEÍCULOS ----------------------
elif pagina == "Clientes e veículos":
    titulo("Clientes e veículos", "Cadastre os proprietários e vincule seus veículos.")
    tab1, tab2, tab3 = st.tabs(["Novo cliente", "Novo veículo", "Consultar cadastros"])

    with tab1:
        st.subheader("Cadastro de cliente")
        with st.form("form_cliente", clear_on_submit=True):
            nome = st.text_input("Nome completo")
            telefone = st.text_input("Telefone")
            enviar = st.form_submit_button("Salvar cliente", type="primary")
        if enviar:
            if not nome.strip() or not telefone.strip():
                st.error("Preencha o nome e o telefone.")
            else:
                st.session_state.clientes.append({
                    "id": proximo_id(st.session_state.clientes),
                    "nome": nome.strip(), "telefone": telefone.strip()
                })
                salvar_csv("clientes")
                st.success("Cliente cadastrado com sucesso!")

    with tab2:
        st.subheader("Cadastro de veículo")
        if not st.session_state.clientes:
            st.warning("Cadastre um cliente antes de adicionar um veículo.")
        else:
            opcoes = {f'{c["nome"]} • ID {c["id"]}': c for c in st.session_state.clientes}
            with st.form("form_veiculo", clear_on_submit=True):
                dono_label = st.selectbox("Proprietário", list(opcoes.keys()))
                placa = st.text_input("Placa", placeholder="ABC1D23").strip().upper()
                modelo = st.text_input("Modelo do veículo", placeholder="Ex.: Fiat Argo 1.0")
                ano = st.number_input("Ano", min_value=1950, max_value=2100, value=2020, step=1)
                enviar_v = st.form_submit_button("Salvar veículo", type="primary")
            if enviar_v:
                if not placa or not modelo.strip():
                    st.error("Placa e modelo são obrigatórios.")
                elif len(placa) not in (7, 8) or not placa.replace("-", "").isalnum():
                    st.error("Informe uma placa válida (7 caracteres, com ou sem hífen).")
                elif localizar_veiculo(placa):
                    st.error("Já existe um veículo cadastrado com essa placa.")
                else:
                    dono = opcoes[dono_label]
                    st.session_state.veiculos.append({
                        "placa": placa, "cliente_id": dono["id"],
                        "modelo": modelo.strip(), "ano": int(ano)
                    })
                    salvar_csv("veiculos")
                    st.success("Veículo cadastrado com sucesso!")

    with tab3:
        st.subheader("Clientes cadastrados")
        busca_cliente = st.text_input("Buscar cliente por nome ou telefone", key="busca_cliente")
        clientes_filtrados = [
            c for c in st.session_state.clientes
            if busca_cliente.lower() in (str(c["nome"]) + str(c["telefone"])).lower()
        ]
        st.dataframe(pd.DataFrame(clientes_filtrados), use_container_width=True, hide_index=True)
        st.subheader("Veículos cadastrados")
        busca_veiculo = st.text_input("Buscar veículo por placa, modelo ou proprietário", key="busca_veiculo")
        lista_v = []
        for v in st.session_state.veiculos:
            dono = localizar_cliente(v["cliente_id"])
            nome_dono = dono["nome"] if dono else "Não localizado"
            if busca_veiculo.lower() in (v["placa"] + v["modelo"] + nome_dono).lower():
                lista_v.append({"Placa": v["placa"], "Modelo": v["modelo"], "Ano": v["ano"], "Proprietário": nome_dono})
        st.dataframe(pd.DataFrame(lista_v), use_container_width=True, hide_index=True)

# ---------------------- SERVIÇOS E PEÇAS ----------------------
elif pagina == "Serviços e peças":
    titulo("Catálogo da oficina", "Mantenha os preços de mão de obra e componentes atualizados.")
    tab1, tab2, tab3 = st.tabs(["Cadastrar serviço", "Cadastrar peça", "Consultar catálogo"])
    with tab1:
        st.subheader("Novo serviço / mão de obra")
        with st.form("form_servico", clear_on_submit=True):
            nome_s = st.text_input("Nome do serviço", placeholder="Ex.: Troca de óleo")
            desc_s = st.text_input("Descrição (opcional)")
            preco_s = st.number_input("Preço da mão de obra (R$)", min_value=0.0, step=10.0, format="%.2f")
            enviar_s = st.form_submit_button("Cadastrar serviço", type="primary")
        if enviar_s:
            if not nome_s.strip():
                st.error("O nome do serviço é obrigatório.")
            elif preco_s <= 0:
                st.error("O preço deve ser maior que zero.")
            elif any(s["nome"].lower() == nome_s.strip().lower() for s in st.session_state.servicos):
                st.error("Já existe um serviço com esse nome.")
            else:
                st.session_state.servicos.append({
                    "id": proximo_id(st.session_state.servicos), "nome": nome_s.strip(),
                    "descricao": desc_s.strip(), "preco": float(preco_s)
                })
                salvar_csv("servicos")
                st.success("Serviço cadastrado!")

    with tab2:
        st.subheader("Nova peça / componente")
        with st.form("form_peca", clear_on_submit=True):
            nome_p = st.text_input("Nome da peça")
            codigo_p = st.text_input("Código identificador")
            preco_p = st.number_input("Preço unitário (R$)", min_value=0.0, step=1.0, format="%.2f")
            estoque_p = st.number_input("Quantidade em estoque", min_value=0, step=1)
            enviar_p = st.form_submit_button("Cadastrar peça", type="primary")
        if enviar_p:
            if not nome_p.strip() or not codigo_p.strip():
                st.error("Nome e código são obrigatórios.")
            elif preco_p <= 0:
                st.error("O preço deve ser maior que zero.")
            elif any(str(p["codigo"]).lower() == codigo_p.strip().lower() for p in st.session_state.pecas):
                st.error("Esse código já está cadastrado.")
            else:
                st.session_state.pecas.append({
                    "id": proximo_id(st.session_state.pecas), "nome": nome_p.strip(),
                    "codigo": codigo_p.strip(), "preco": float(preco_p), "estoque": int(estoque_p)
                })
                salvar_csv("pecas")
                st.success("Peça cadastrada!")

    with tab3:
        st.subheader("Serviços cadastrados")
        st.dataframe(pd.DataFrame([
            {"ID": s["id"], "Serviço": s["nome"], "Descrição": s["descricao"], "Preço": moeda(s["preco"])}
            for s in st.session_state.servicos
        ]), use_container_width=True, hide_index=True)
        st.subheader("Peças cadastradas")
        st.dataframe(pd.DataFrame([
            {"ID": p["id"], "Peça": p["nome"], "Código": p["codigo"], "Preço": moeda(p["preco"]), "Estoque": p["estoque"]}
            for p in st.session_state.pecas
        ]), use_container_width=True, hide_index=True)

# ---------------------- ORDENS DE SERVIÇO ----------------------
elif pagina == "Ordens de serviço":
    titulo("Ordens de serviço", "Abra atendimentos, lance itens e acompanhe cada etapa.")
    tab1, tab2 = st.tabs(["Abrir nova OS", "Gerenciar ordens"])

    with tab1:
        st.subheader("Abertura de ordem")
        if not st.session_state.clientes or not st.session_state.veiculos:
            st.warning("Para abrir uma OS, cadastre pelo menos um cliente e um veículo.")
        else:
            veiculos_opcoes = {}
            for v in st.session_state.veiculos:
                dono = localizar_cliente(v["cliente_id"])
                if dono:
                    veiculos_opcoes[f'{v["placa"]} • {v["modelo"]} • {dono["nome"]}'] = (v, dono)
            with st.form("form_os"):
                escolha_v = st.selectbox("Veículo / proprietário", list(veiculos_opcoes.keys()))
                descricao = st.text_area("Problema relatado / descrição do atendimento")
                servicos_escolhidos = st.multiselect(
                    "Serviços de mão de obra",
                    [f'{s["nome"]} — {moeda(s["preco"])}' for s in st.session_state.servicos]
                )
                pecas_escolhidas = st.multiselect(
                    "Peças para incluir (uma unidade de cada)",
                    [f'{p["nome"]} — {moeda(p["preco"])} • estoque: {p["estoque"]}' for p in st.session_state.pecas]
                )
                abrir = st.form_submit_button("Criar ordem de serviço", type="primary")
            if abrir:
                if not descricao.strip():
                    st.error("Descreva o problema ou serviço solicitado.")
                else:
                    veiculo, dono = veiculos_opcoes[escolha_v]
                    itens = []
                    for escolha in servicos_escolhidos:
                        nome_item = escolha.split(" — ")[0]
                        serv = next(s for s in st.session_state.servicos if s["nome"] == nome_item)
                        itens.append({"tipo": "Mão de obra", "nome": serv["nome"], "preco": float(serv["preco"]), "quantidade": 1})
                    estoque_ok = True
                    for escolha in pecas_escolhidas:
                        nome_item = escolha.split(" — ")[0]
                        peca = next(p for p in st.session_state.pecas if p["nome"] == nome_item)
                        if int(peca["estoque"]) < 1:
                            estoque_ok = False
                            st.error(f'Estoque insuficiente para a peça: {peca["nome"]}.')
                    if estoque_ok:
                        for escolha in pecas_escolhidas:
                            nome_item = escolha.split(" — ")[0]
                            peca = next(p for p in st.session_state.pecas if p["nome"] == nome_item)
                            itens.append({"tipo": "Peça", "nome": peca["nome"], "preco": float(peca["preco"]), "quantidade": 1})
                        novo_id = proximo_id(st.session_state.ordens)
                        subtotal, desconto, total = calcular_totais(itens)
                        st.session_state.ordens.append({
                            "id": novo_id, "cliente_id": dono["id"], "placa": veiculo["placa"],
                            "descricao": descricao.strip(), "status": "Aguardando",
                            "itens_json": json.dumps(itens, ensure_ascii=False),
                            "subtotal": subtotal, "desconto": desconto, "total": total,
                            "pagamento": "", "data_abertura": datetime.now().strftime("%d/%m/%Y %H:%M"),
                            "data_conclusao": ""
                        })
                        # A baixa das peças acontece ao concluir a OS, não na abertura.
                        salvar_csv("ordens")
                        st.success(f"OS #{novo_id} criada com sucesso!")

    with tab2:
        st.subheader("Ordens cadastradas")
        if not st.session_state.ordens:
            st.info("Nenhuma ordem de serviço cadastrada.")
        else:
            filtro_status = st.selectbox("Filtrar por status", ["Todos", "Aguardando", "Em Manutenção", "Concluída"])
            for ordem in st.session_state.ordens:
                if filtro_status != "Todos" and ordem["status"] != filtro_status:
                    continue
                dono = localizar_cliente(ordem["cliente_id"])
                with st.expander(f'OS #{ordem["id"]} • {ordem["placa"]} • {ordem["status"]}'):
                    st.write(f'**Cliente:** {dono["nome"] if dono else "Não localizado"}')
                    st.write(f'**Descrição:** {ordem["descricao"]}')
                    itens = carregar_itens_ordem(ordem)
                    if itens:
                        st.dataframe(pd.DataFrame([
                            {"Tipo": i["tipo"], "Item": i["nome"], "Qtd.": i["quantidade"], "Unitário": moeda(i["preco"]),
                             "Total": moeda(float(i["preco"]) * int(i["quantidade"]))}
                            for i in itens
                        ]), use_container_width=True, hide_index=True)
                    st.write(f'**Subtotal:** {moeda(ordem["subtotal"])}  |  **Desconto:** {moeda(ordem["desconto"])}  |  **Total:** {moeda(ordem["total"])}')
                    if ordem["status"] != "Concluída":
                        col_a, col_b = st.columns([2, 1])
                        with col_a:
                            novo_status = st.selectbox(
                                "Atualizar status", ["Aguardando", "Em Manutenção", "Concluída"],
                                index=["Aguardando", "Em Manutenção", "Concluída"].index(ordem["status"]),
                                key=f"status_{ordem['id']}"
                            )
                        with col_b:
                            pagamento = st.selectbox("Pagamento", ["Não definido", "À vista", "Cartão / outro"],
                                                     key=f"pag_{ordem['id']}")
                        if st.button("Salvar atualização", key=f"salvar_{ordem['id']}"):
                            if novo_status == "Concluída":
                                if pagamento == "Não definido":
                                    st.error("Selecione a forma de pagamento para concluir a OS.")
                                else:
                                    # Confere estoque de todas as peças antes de finalizar.
                                    pecas_os = [i for i in itens if i["tipo"] == "Peça"]
                                    faltas = []
                                    for item in pecas_os:
                                        peca = next((p for p in st.session_state.pecas if p["nome"] == item["nome"]), None)
                                        if not peca or int(peca["estoque"]) < int(item["quantidade"]):
                                            faltas.append(item["nome"])
                                    if faltas:
                                        st.error("Estoque insuficiente ou peça não cadastrada: " + ", ".join(faltas))
                                    else:
                                        for item in pecas_os:
                                            peca = next(p for p in st.session_state.pecas if p["nome"] == item["nome"])
                                            peca["estoque"] = int(peca["estoque"]) - int(item["quantidade"])
                                        ordem["status"] = "Concluída"
                                        ordem["pagamento"] = pagamento
                                        ordem["data_conclusao"] = datetime.now().strftime("%d/%m/%Y %H:%M")
                                        atualizar_ordem(ordem)
                                        salvar_csv("pecas")
                                        st.success("OS concluída e estoque atualizado.")
                                        st.rerun()
                            else:
                                ordem["status"] = novo_status
                                atualizar_ordem(ordem)
                                st.success("Status atualizado.")
                                st.rerun()
                    else:
                        st.success(f'Concluída em {ordem.get("data_conclusao", "")} • Pagamento: {ordem.get("pagamento", "")}')

# ---------------------- HISTÓRICO POR PLACA ----------------------
elif pagina == "Histórico por placa":
    titulo("Histórico de manutenções", "Consulte todas as ordens associadas a uma placa.")
    placa_busca = st.text_input("Digite a placa do veículo", placeholder="ABC1D23").strip().upper()
    if placa_busca:
        encontrados = [o for o in st.session_state.ordens if str(o["placa"]).upper() == placa_busca]
        if encontrados:
            st.success(f"{len(encontrados)} ordem(ns) encontrada(s) para {placa_busca}.")
            for o in sorted(encontrados, key=lambda x: x.get("data_abertura", ""), reverse=True):
                dono = localizar_cliente(o["cliente_id"])
                with st.expander(f'OS #{o["id"]} • {o["status"]} • {o["data_abertura"]}', expanded=True):
                    st.write(f'**Proprietário:** {dono["nome"] if dono else "Não localizado"}')
                    st.write(f'**Descrição:** {o["descricao"]}')
                    itens = carregar_itens_ordem(o)
                    if itens:
                        st.dataframe(pd.DataFrame([
                            {"Tipo": i["tipo"], "Item": i["nome"], "Quantidade": i["quantidade"],
                             "Preço unitário": moeda(i["preco"])}
                            for i in itens
                        ]), use_container_width=True, hide_index=True)
                    st.write(f'**Subtotal:** {moeda(o["subtotal"])}')
                    st.write(f'**Desconto:** {moeda(o["desconto"])}')
                    st.write(f'**Total líquido:** {moeda(o["total"])}')
                    if o["status"] == "Concluída":
                        st.caption(f'Pagamento: {o["pagamento"]} • Conclusão: {o["data_conclusao"]}')
        else:
            st.warning("Nenhuma manutenção encontrada para essa placa.")

st.sidebar.divider()
st.sidebar.caption("© Equipe 07 — Sistema de Oficina Mecânica")
