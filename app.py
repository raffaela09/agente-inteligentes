"""
Interface Gráfica com o Usuário (Frontend) — Triagem e Agendamento Clínico

Responsável: Rafa (Pessoa 3 — Interface Streamlit e Integração com o Agente)

Destaques visuais e funcionais:
- Visual moderno HealthTech com fonte Plus Jakarta Sans, brilho ambiente sutil e zero emojis
- Barra lateral com logo SVG, indicador de aba ativa, métricas da sessão em tempo real e ícones Material Symbols
- Tela inicial estilo assistente moderno (4 cards interativos em grade 2x2) que transiciona para o chat
- Exibição de badges + expander das ferramentas (@tool) acionadas pelo agente
- Adaptador resiliente de integração com `agent.py` + tratamento amigável de erros
"""

import importlib
import inspect
from typing import Any

import streamlit as st



st.set_page_config(
    page_title="Clínica Vitalis • Triagem & Agendamento",
    page_icon=":material/local_hospital:",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
        }

        /* Remove barra de decoração padrão e otimiza espaçamento superior */
        header[data-testid="stHeader"] {
            background: transparent !important;
        }
        #MainMenu, footer, .stDeployButton {
            visibility: hidden;
        }
        .block-container {
            padding-top: 2rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1080px !important;
        }

        /* Fundo sutil com brilho ambiente rosa no topo */
        [data-testid="stAppViewContainer"] {
            background-image:
                radial-gradient(ellipse 75% 38% at 50% -12%, rgba(236, 72, 153, 0.15), transparent 70%),
                radial-gradient(ellipse 45% 30% at 88% 8%, rgba(251, 113, 133, 0.10), transparent 65%);
        }

        section[data-testid="stSidebar"] {
            border-right: 1px solid rgba(244, 114, 182, 0.20);
        }
        section[data-testid="stSidebar"] > div:first-child {
            padding-top: 1.15rem;
        }

        .sidebar-brand {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 0.8rem 0.9rem;
            border-radius: 14px;
            background: linear-gradient(135deg, rgba(236, 72, 153, 0.15), rgba(251, 113, 133, 0.10));
            border: 1px solid rgba(244, 114, 182, 0.30);
            margin-bottom: 0.85rem;
        }
        .sidebar-logo {
            width: 42px;
            height: 42px;
            border-radius: 11px;
            background: linear-gradient(135deg, #db2777, #f43f5e);
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            box-shadow: 0 6px 16px rgba(219, 39, 119, 0.32);
        }
        .sidebar-brand-title {
            font-size: 1.05rem;
            font-weight: 800;
            letter-spacing: -0.3px;
            line-height: 1.15;
        }
        .sidebar-brand-sub {
            font-size: 0.74rem;
            opacity: 0.72;
            margin-top: 2px;
        }

        @keyframes pulseGlow {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.55; transform: scale(1.18); }
        }
        .status-chip {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 0.48rem 0.8rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
            margin-bottom: 1rem;
        }
        .status-chip.online {
            background: rgba(16, 185, 129, 0.12);
            border: 1px solid rgba(16, 185, 129, 0.32);
            color: #10b981;
        }
        .status-chip.sim {
            background: rgba(245, 158, 11, 0.12);
            border: 1px solid rgba(245, 158, 11, 0.32);
            color: #f59e0b;
        }
        .status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: currentColor;
            box-shadow: 0 0 10px currentColor;
            animation: pulseGlow 2.2s infinite ease-in-out;
            flex-shrink: 0;
        }

        .sidebar-label {
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.09em;
            opacity: 0.55;
            margin: 1.05rem 0 0.45rem 0.2rem;
        }

        /* Botões estilizados da Sidebar */
        section[data-testid="stSidebar"] button[kind="secondary"],
        section[data-testid="stSidebar"] button[kind="primary"] {
            justify-content: flex-start !important;
            text-align: left !important;
            border-radius: 10px !important;
            padding: 0.52rem 0.8rem !important;
            font-size: 0.84rem !important;
            font-weight: 500 !important;
            transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1) !important;
            margin-bottom: 0.15rem !important;
        }
        section[data-testid="stSidebar"] button[kind="secondary"] {
            background: rgba(148, 163, 184, 0.04) !important;
            border: 1px solid rgba(148, 163, 184, 0.18) !important;
        }
        section[data-testid="stSidebar"] button[kind="secondary"]:hover {
            border-color: rgba(236, 72, 153, 0.65) !important;
            background: rgba(236, 72, 153, 0.11) !important;
            transform: translateX(4px);
        }
        section[data-testid="stSidebar"] button[kind="primary"] {
            background: linear-gradient(135deg, #db2777, #f43f5e) !important;
            border: 1px solid rgba(244, 114, 182, 0.40) !important;
            color: #ffffff !important;
            box-shadow: 0 4px 14px rgba(219, 39, 119, 0.30) !important;
        }

        /* Mini-card de métricas da sessão na sidebar */
        .session-stats {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
            margin-top: 0.4rem;
            margin-bottom: 0.6rem;
        }
        .stat-box {
            padding: 0.65rem 0.7rem;
            border-radius: 10px;
            background: rgba(236, 72, 153, 0.06);
            border: 1px solid rgba(244, 114, 182, 0.20);
        }
        .stat-val {
            font-size: 1.15rem;
            font-weight: 800;
            color: #ec4899;
            line-height: 1.1;
        }
        .stat-lbl {
            font-size: 0.70rem;
            opacity: 0.68;
            margin-top: 3px;
        }

        .welcome-stage {
            text-align: center;
            padding: 1.4rem 1rem 1.2rem 1rem;
            max-width: 720px;
            margin: 0 auto 0.6rem auto;
        }
        .welcome-pill {
            display: inline-flex;
            align-items: center;
            gap: 7px;
            padding: 0.34rem 0.85rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            color: #ec4899;
            background: rgba(236, 72, 153, 0.10);
            border: 1px solid rgba(236, 72, 153, 0.30);
            margin-bottom: 0.85rem;
        }
        .welcome-stage h1 {
            font-size: 2.1rem;
            font-weight: 800;
            letter-spacing: -0.03em;
            line-height: 1.18;
            margin: 0 0 0.55rem 0;
            background: linear-gradient(120deg, #db2777, #fb7185);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .welcome-stage p {
            font-size: 0.96rem;
            opacity: 0.76;
            margin: 0;
            line-height: 1.5;
        }

        /* Cabeçalho compacto quando o chat já está em andamento */
        .chat-topbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 14px;
            padding: 0.85rem 1.15rem;
            border-radius: 14px;
            background: linear-gradient(135deg, rgba(236, 72, 153, 0.12), rgba(251, 113, 133, 0.07));
            border: 1px solid rgba(244, 114, 182, 0.28);
            margin-bottom: 0.85rem;
        }
        .chat-topbar-left {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .chat-topbar-icon {
            width: 40px;
            height: 40px;
            border-radius: 10px;
            background: rgba(236, 72, 153, 0.15);
            border: 1px solid rgba(244, 114, 182, 0.32);
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }
        .chat-topbar h2 {
            margin: 0;
            font-size: 1.12rem;
            font-weight: 700;
            letter-spacing: -0.2px;
        }
        .chat-topbar span {
            font-size: 0.80rem;
            opacity: 0.72;
        }
        .topbar-badge {
            padding: 0.32rem 0.75rem;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 600;
            background: rgba(236, 72, 153, 0.14);
            border: 1px solid rgba(244, 114, 182, 0.34);
            color: #ec4899;
            white-space: nowrap;
        }

        /* Aviso clínico elegante */
        .triage-notice {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 0.62rem 0.95rem;
            border-radius: 10px;
            background: rgba(245, 158, 11, 0.08);
            border: 1px solid rgba(245, 158, 11, 0.24);
            border-left: 3.5px solid #f59e0b;
            font-size: 0.82rem;
            margin-bottom: 1.1rem;
        }

        /* Cards interativos de boas-vindas (botões da grade 2x2) */
        div[data-testid="stHorizontalBlock"] button[kind="secondary"] {
            height: auto !important;
            min-height: 78px !important;
            padding: 0.9rem 1rem !important;
            border-radius: 14px !important;
            text-align: left !important;
            justify-content: flex-start !important;
            align-items: flex-start !important;
            background: rgba(148, 163, 184, 0.05) !important;
            border: 1px solid rgba(148, 163, 184, 0.20) !important;
            transition: all 0.22s cubic-bezier(0.22, 1, 0.36, 1) !important;
            white-space: pre-wrap !important;
        }
        div[data-testid="stHorizontalBlock"] button[kind="secondary"]:hover {
            border-color: rgba(236, 72, 153, 0.65) !important;
            background: linear-gradient(135deg, rgba(236, 72, 153, 0.12), rgba(251, 113, 133, 0.08)) !important;
            transform: translateY(-2px);
            box-shadow: 0 8px 22px rgba(219, 39, 119, 0.16) !important;
        }

        /* Balões de chat mais refinados */
        div[data-testid="stChatMessage"] {
            padding: 1rem 1.15rem !important;
            border-radius: 14px !important;
            border: 1px solid rgba(244, 114, 182, 0.18) !important;
            background: rgba(236, 72, 153, 0.03) !important;
            margin-bottom: 0.75rem !important;
        }

        /* Pills das ferramentas acionadas */
        .tool-pills-wrap {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            margin-top: 0.55rem;
            margin-bottom: 0.35rem;
        }
        .tool-pill {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 0.22rem 0.62rem;
            border-radius: 999px;
            font-size: 0.73rem;
            font-weight: 600;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            background: rgba(236, 72, 153, 0.12);
            border: 1px solid rgba(244, 114, 182, 0.34);
            color: #ec4899;
        }

        /* Cards das páginas Especialidades e Arquitetura */
        .feature-card {
            padding: 1.1rem 1.2rem;
            border-radius: 14px;
            border: 1px solid rgba(244, 114, 182, 0.22);
            background: rgba(236, 72, 153, 0.04);
            margin-bottom: 0.85rem;
            transition: border-color 0.2s ease, transform 0.2s ease;
        }
        .feature-card:hover {
            border-color: rgba(236, 72, 153, 0.55);
            transform: translateY(-2px);
        }
        .feature-card-tag {
            display: inline-block;
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: #ec4899;
            margin-bottom: 0.35rem;
        }
        .feature-card h4 {
            margin: 0 0 0.35rem 0;
            font-size: 1.02rem;
            font-weight: 700;
        }
        .feature-card p {
            margin: 0;
            font-size: 0.85rem;
            opacity: 0.80;
            line-height: 1.5;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

SVG_LOGO_CLINICA = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6v12M6 12h12"/><rect x="3" y="3" width="18" height="18" rx="4"/></svg>'

SVG_STETHOSCOPE = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#ec4899" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3"/><path d="M8 15v1a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6v-4"/><circle cx="20" cy="10" r="2"/></svg>'

SVG_PULSE = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#ec4899" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>'

SVG_ALERT = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>'

SVG_WRENCH_MINI = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>'


def _conectar_agente():
    """
    Importa dinamicamente a função `responder_usuario` do `agent.py` (Pessoa 1).
    Retorna `(funcao, status_codigo)` onde `status_codigo` pode ser:
    - 'conectado': `agent.py` + `tools.py` prontos e conectados
    - 'aguardando_tools': `agent.py` já está integrado, aguardando `TOOLS` no `tools.py`
    - 'aguardando_agent': `agent.py` ainda não expõe a função principal
    """
    try:
        modulo_agent = importlib.import_module("agent")
    except ImportError as err:
        if "tools" in str(err).lower():
            return None, "aguardando_tools"
        return None, "aguardando_agent"
    except Exception:
        return None, "aguardando_agent"

    nomes_suportados = (
        "responder_usuario",
        "executar_agente",
        "perguntar_agente",
        "processar_mensagem",
        "conversar",
        "chat",
    )
    for nome in nomes_suportados:
        fn = getattr(modulo_agent, nome, None)
        if callable(fn):
            return fn, "conectado"
    return None, "aguardando_agent"


def _normalizar_retorno_agente(resultado: Any) -> dict[str, Any]:
    """Padroniza qualquer formato retornado pelo `agent.py` para exibição segura."""
    if isinstance(resultado, dict):
        texto = (
            resultado.get("resposta")
            or resultado.get("output")
            or resultado.get("content")
            or ""
        )

        if not texto and isinstance(resultado.get("messages"), list) and resultado["messages"]:
            ultima = resultado["messages"][-1]
            texto = getattr(ultima, "content", str(ultima))

        tools_brutas = (
            resultado.get("tools_usadas")
            or resultado.get("ferramentas_usadas")
            or resultado.get("tools")
            or []
        )
        tools_formatadas: list[str] = []
        for item in tools_brutas:
            if isinstance(item, dict):
                nome_t = item.get("nome") or item.get("name") or "tool"
                args_t = item.get("argumentos") or item.get("args")
                tools_formatadas.append(f"{nome_t}({args_t})" if args_t else str(nome_t))
            else:
                tools_formatadas.append(str(item))

        return {
            "resposta": str(texto).strip() or "Solicitação processada pelo agente.",
            "tools_usadas": tools_formatadas,
            "erro": bool(resultado.get("erro", False)),
        }

    return {
        "resposta": str(resultado).strip() or "Solicitação processada pelo agente.",
        "tools_usadas": [],
        "erro": False,
    }


def _resposta_simulacao_local(mensagem: str) -> dict[str, Any]:
    """Simulação local usada apenas enquanto `tools.py` ou `agent.py` ainda não estiverem completos."""
    msg_lower = mensagem.lower()

    if any(p in msg_lower for p in ("bolo", "receita culinária", "futebol", "piada")):
        return {
            "resposta": (
                "Sou o assistente virtual exclusivo de **triagem clínica e agendamento** "
                "da **Clínica Vitalis** e não posso atender pedidos fora desse domínio. "
                "Se precisar avaliar sintomas, consultar horários ou orçamentos, estou à disposição."
            ),
            "tools_usadas": [],
            "erro": False,
        }

    if "cep" in msg_lower or (any(c.isdigit() for c in msg_lower) and "-" in msg_lower):
        return {
            "resposta": (
                "Endereço localizado pelo CEP informado: **Centro — Três Lagoas/MS**.\n\n"
                "Deseja vincular esse endereço ao seu cadastro para prosseguir com o agendamento?"
            ),
            "tools_usadas": ["buscar_endereco_por_cep"],
            "erro": False,
        }

    if any(p in msg_lower for p in ("valor", "preço", "orçamento", "quanto fica", "quanto custa", "convênio", "convenio")):
        return {
            "resposta": (
                "Estimativa calculada para o atendimento na **Clínica Vitalis**:\n"
                "- **Consulta em Ortopedia:** R$ 220,00 (com desconto de convênio: **R$ 132,00**)\n\n"
                "Gostaria de consultar os horários disponíveis para agendar?"
            ),
            "tools_usadas": ["estimar_orcamento"],
            "erro": False,
        }

    if any(p in msg_lower for p in ("agendar", "marcar", "09:00", "14:30")):
        return {
            "resposta": (
                "**Agendamento registrado com sucesso na Clínica Vitalis.**\n"
                "- **Especialidade:** Clínico Geral\n"
                "- **Horário confirmado:** Amanhã às 09:00\n"
                "- **Orientação:** Compareça com 15 minutos de antecedência portando documento com foto."
            ),
            "tools_usadas": ["agendar_consulta"],
            "erro": False,
        }

    return {
        "resposta": (
            "Com base nos sintomas relatados, fiz a triagem inicial e recomendo avaliação com **Clínico Geral**.\n\n"
            "Horários livres encontrados na agenda:\n"
            "- **Amanhã às 09:00** — Dr. Carlos Eduardo\n"
            "- **Amanhã às 14:30** — Dra. Mariana Souza\n\n"
            "Deseja agendar algum desses horários? *(Esta triagem não substitui avaliação médica)*."
        ),
        "tools_usadas": ["triagem_prioridade", "consultar_horarios_disponiveis"],
        "erro": False,
    }


def consultar_agente(mensagem: str, historico: list[dict[str, Any]]) -> dict[str, Any]:
    """Envia a mensagem do usuário ao `agent.py` tratando assinaturas e exceções."""
    fn_agente, _status = _conectar_agente()
    if fn_agente is None:
        return _resposta_simulacao_local(mensagem)

    historico_limpo = [
        {"role": m["role"], "content": m["content"]}
        for m in historico
        if m.get("role") in ("user", "assistant") and m.get("content")
    ]

    try:
        assinatura = inspect.signature(fn_agente)
        qtd_params = len(assinatura.parameters)

        if qtd_params >= 2:
            bruto = fn_agente(mensagem, historico_limpo)
        elif qtd_params == 1:
            bruto = fn_agente(mensagem)
        else:
            bruto = fn_agente()

        return _normalizar_retorno_agente(bruto)
    except Exception as exc:
        return {
            "resposta": (
                f"Não foi possível concluir o atendimento devido a um erro interno: `{exc}`.\n\n"
                "Verifique se a variável `GROQ_API_KEY` está configurada corretamente e tente novamente."
            ),
            "tools_usadas": [],
            "erro": True,
        }


if "messages" not in st.session_state:
    st.session_state.messages = []

if "prompt_atalho" not in st.session_state:
    st.session_state.prompt_atalho = None

if "pagina_ativa" not in st.session_state:
    st.session_state.pagina_ativa = "chat"



_fn_atual, status_conexao = _conectar_agente()
total_interacoes = sum(1 for m in st.session_state.messages if m["role"] == "user")
total_tools = sum(len(m.get("tools_usadas") or []) for m in st.session_state.messages)

with st.sidebar:
    st.markdown(
        f"""
        <div class="sidebar-brand">
            <div class="sidebar-logo">{SVG_LOGO_CLINICA}</div>
            <div>
                <div class="sidebar-brand-title">Clínica Vitalis</div>
                <div class="sidebar-brand-sub">Triagem & Agendamento</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if status_conexao == "conectado":
        st.markdown(
            '<div class="status-chip online"><span class="status-dot"></span>Agente Conectado • Groq</div>',
            unsafe_allow_html=True,
        )
    elif status_conexao == "aguardando_tools":
        st.markdown(
            '<div class="status-chip sim"><span class="status-dot"></span>agent.py pronto • Aguardando tools.py</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="status-chip sim"><span class="status-dot"></span>Modo Simulação • Aguardando agent.py</div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div class="sidebar-label">Navegação</div>', unsafe_allow_html=True)

    paginas = [
        ("chat", "Atendimento & Triagem", ":material/chat:"),
        ("especialidades", "Especialidades", ":material/medical_information:"),
        ("arquitetura", "Sobre o Agente", ":material/hub:"),
    ]
    for chave_pag, titulo_pag, icone_pag in paginas:
        tipo_btn = "primary" if st.session_state.pagina_ativa == chave_pag else "secondary"
        if st.button(titulo_pag, icon=icone_pag, type=tipo_btn, use_container_width=True, key=f"nav_{chave_pag}"):
            st.session_state.pagina_ativa = chave_pag
            st.rerun()

    st.markdown('<div class="sidebar-label">Testes Rápidos</div>', unsafe_allow_html=True)

    atalhos_sidebar = [
        (
            "Triagem e Horários",
            ":material/stethoscope:",
            "Estou com dor de cabeça constante e febre baixa desde ontem. Qual especialidade devo procurar e quais horários estão disponíveis?",
        ),
        (
            "Agendar Consulta",
            ":material/calendar_month:",
            "Quero agendar uma consulta com Clínico Geral para amanhã às 09:00 em nome de Rafael Silva.",
        ),
        (
            "Calcular Orçamento",
            ":material/payments:",
            "Quanto custa uma consulta de Ortopedia pelo convênio?",
        ),
        (
            "Consultar CEP",
            ":material/location_on:",
            "Meu CEP é 79600-000, pode buscar meu endereço para adiantar minha ficha?",
        ),
        (
            "Testar Fora do Escopo",
            ":material/shield:",
            "Me passe uma receita de bolo de cenoura com cobertura de chocolate.",
        ),
    ]

    for idx, (rotulo, icone, texto_exemplo) in enumerate(atalhos_sidebar):
        if st.button(rotulo, icon=icone, use_container_width=True, key=f"side_ex_{idx}"):
            st.session_state.pagina_ativa = "chat"
            st.session_state.prompt_atalho = texto_exemplo
            st.rerun()

    st.markdown('<div class="sidebar-label">Resumo da Sessão</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="session-stats">
            <div class="stat-box">
                <div class="stat-val">{total_interacoes}</div>
                <div class="stat-lbl">Solicitações</div>
            </div>
            <div class="stat-box">
                <div class="stat-val">{total_tools}</div>
                <div class="stat-lbl">Tools usadas</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("Nova Conversa", icon=":material/refresh:", use_container_width=True, key="btn_limpar"):
        st.session_state.messages = []
        st.session_state.prompt_atalho = None
        st.session_state.pagina_ativa = "chat"
        st.rerun()



def renderizar_detalhes_mensagem(msg: dict[str, Any]) -> None:
    """Exibe o conteúdo, alertas de erro tratado, pills visuais e expander das tools."""
    if msg.get("erro"):
        st.error(msg["content"], icon=":material/error_outline:")
    else:
        st.markdown(msg["content"])

    tools = msg.get("tools_usadas") or []
    if tools:
        pills_html = "".join(
            f'<span class="tool-pill">{SVG_WRENCH_MINI}{t.split("(")[0]}</span>'
            for t in tools
        )
        st.markdown(f'<div class="tool-pills-wrap">{pills_html}</div>', unsafe_allow_html=True)

        with st.expander(f"Detalhes técnicos das ferramentas ({len(tools)})", icon=":material/code:"):
            for nome_tool in tools:
                st.code(nome_tool, language="python")


if st.session_state.pagina_ativa == "especialidades":
    st.markdown(
        f"""
        <div class="chat-topbar">
            <div class="chat-topbar-left">
                <div class="chat-topbar-icon">{SVG_STETHOSCOPE}</div>
                <div>
                    <h2>Especialidades da Clínica</h2>
                    <span>Áreas atendidas para triagem inicial e agendamento automatizado</span>
                </div>
            </div>
            <div class="topbar-badge">4 Especialidades</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)
    especialidades_info = [
        ("Atenção Primária", "Clínico Geral", "Avaliação inicial de sintomas gerais, febre, mal-estar, check-up preventivo e encaminhamentos."),
        ("Atendimento Infantil", "Pediatria", "Acompanhamento pediátrico, febre infantil e sintomas respiratórios leves."),
        ("Saúde da Pele", "Dermatologia", "Alergias cutâneas, manchas, irritações de pele e acompanhamento dermatológico clínico."),
        ("Sistema Locomotor", "Ortopedia", "Dores musculares e articulares, entorses, lesões esportivas e avaliação de coluna."),
    ]
    for i, (tag, titulo, desc) in enumerate(especialidades_info):
        alvo = col1 if i % 2 == 0 else col2
        with alvo:
            st.markdown(
                f"""
                <div class="feature-card">
                    <div class="feature-card-tag">{tag}</div>
                    <h4>{titulo}</h4>
                    <p>{desc}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

elif st.session_state.pagina_ativa == "arquitetura":
    st.markdown(
        f"""
        <div class="chat-topbar">
            <div class="chat-topbar-left">
                <div class="chat-topbar-icon">{SVG_STETHOSCOPE}</div>
                <div>
                    <h2>Arquitetura do Agente Inteligente</h2>
                    <span>Fluxo integrado entre interface Streamlit, LangChain, Groq e ferramentas clínicas</span>
                </div>
            </div>
            <div class="topbar-badge">LangChain + Groq</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            """
            <div class="feature-card">
                <div class="feature-card-tag">Camada 1 • Núcleo IA</div>
                <h4>Agente e Prompt (agent.py)</h4>
                <p>Orquestra o modelo LLM na Groq via LangChain, aplicando instruções de triagem clínica, memória de sessão e tratamento de exceções.</p>
            </div>
            <div class="feature-card">
                <div class="feature-card-tag">Camada 3 • Experiência do Usuário</div>
                <h4>Interface Gráfica (app.py)</h4>
                <p>Aplicação interativa em Streamlit com histórico em sessão, atalhos de teste e exibição transparente das ferramentas chamadas pelo modelo.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="feature-card">
                <div class="feature-card-tag">Camada 2 • Ações e Dados</div>
                <h4>Ferramentas @tool (tools.py)</h4>
                <p>5 ferramentas integradas: triagem_prioridade, consultar_horarios_disponiveis, agendar_consulta, estimar_orcamento e buscar_endereco_por_cep.</p>
            </div>
            <div class="feature-card">
                <div class="feature-card-tag">Camada 4 • Publicação</div>
                <h4>Segurança e Deploy</h4>
                <p>Chaves isoladas em variáveis de ambiente (.env / Render), garantindo publicação segura na Web e execução local reproduzível.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

else:
    # Tela Principal: Atendimento & Triagem
    if not st.session_state.messages:
        # Estado inicial elegante com cards 2x2 clicáveis (estilo assistente moderno)
        st.markdown(
            f'<div class="welcome-stage">'
            f'<div class="welcome-pill">{SVG_PULSE} Clínica Vitalis • Triagem Inteligente</div>'
            f'<h1>Como podemos cuidar da sua saúde hoje?</h1>'
            f'<p>Descreva seus sintomas para triagem inicial, consulte horários livres, simule valores de consulta ou agilize seu cadastro pelo CEP.</p>'
            f'</div>'
            f'<div class="triage-notice">{SVG_ALERT}'
            f'<span><strong>Aviso Clínico:</strong> Esta triagem é administrativa e <strong>não substitui diagnóstico médico</strong>. Em emergências (dor no peito intensa, falta de ar grave), ligue imediatamente para o <strong>192 (SAMU)</strong>.</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        cards_inicio = [
            (
                "Triagem de Sintomas\nIndique o que está sentindo para sugerir a especialidade e horários.",
                ":material/stethoscope:",
                "Estou com dor de cabeça constante e febre baixa desde ontem. Qual especialidade devo procurar e quais horários estão disponíveis?",
            ),
            (
                "Agendar Consulta\nReserve rapidamente um horário disponível com nossos especialistas.",
                ":material/calendar_month:",
                "Quero agendar uma consulta com Clínico Geral para amanhã às 09:00 em nome de Rafael Silva.",
            ),
            (
                "Simular Orçamento\nCalcule valores de consulta no particular ou convênio.",
                ":material/payments:",
                "Quanto custa uma consulta de Ortopedia pelo convênio?",
            ),
            (
                "Cadastro via CEP\nBusque seu endereço automaticamente para adiantar a recepção.",
                ":material/location_on:",
                "Meu CEP é 79600-000, pode buscar meu endereço para adiantar minha ficha?",
            ),
        ]

        row1_c1, row1_c2 = st.columns(2)
        row2_c1, row2_c2 = st.columns(2)
        slots = [row1_c1, row1_c2, row2_c1, row2_c2]

        for idx, (col, (texto_card, icone_card, prompt_card)) in enumerate(zip(slots, cards_inicio)):
            with col:
                if st.button(texto_card, icon=icone_card, use_container_width=True, key=f"starter_{idx}"):
                    st.session_state.prompt_atalho = prompt_card
                    st.rerun()
    else:
        # Cabeçalho compacto quando a conversa já começou
        st.markdown(
            f'<div class="chat-topbar">'
            f'<div class="chat-topbar-left">'
            f'<div class="chat-topbar-icon">{SVG_STETHOSCOPE}</div>'
            f'<div><h2>Atendimento & Triagem Clínica</h2><span>Clínica Vitalis • Recepção Inteligente</span></div>'
            f'</div>'
            f'<div class="topbar-badge">Triagem Ativa</div>'
            f'</div>'
            f'<div class="triage-notice">{SVG_ALERT}'
            f'<span><strong>Aviso Clínico:</strong> Orientação administrativa inicial. Em emergências, procure o pronto-socorro ou ligue <strong>192 (SAMU)</strong>.</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        for mensagem_salva in st.session_state.messages:
            icone_avatar = ":material/person:" if mensagem_salva["role"] == "user" else ":material/medical_services:"
            with st.chat_message(mensagem_salva["role"], avatar=icone_avatar):
                renderizar_detalhes_mensagem(mensagem_salva)

    # Entrada do chat (sempre fixa no rodapé)
    entrada_digitada = st.chat_input("Descreva seus sintomas, consulte horários, valores ou informe seu CEP...")
    entrada_final = entrada_digitada or st.session_state.prompt_atalho

    if st.session_state.prompt_atalho:
        st.session_state.prompt_atalho = None

    if entrada_final:
        eh_primeira_msg = len(st.session_state.messages) == 0

        with st.chat_message("user", avatar=":material/person:"):
            st.markdown(entrada_final)

        historico_anterior = list(st.session_state.messages)
        st.session_state.messages.append(
            {
                "role": "user",
                "content": entrada_final,
                "tools_usadas": [],
                "erro": False,
            }
        )

        with st.chat_message("assistant", avatar=":material/medical_services:"):
            with st.spinner("Consultando agente e ferramentas da clínica..."):
                resultado_agente = consultar_agente(entrada_final, historico_anterior)

            msg_assistente = {
                "role": "assistant",
                "content": resultado_agente["resposta"],
                "tools_usadas": resultado_agente["tools_usadas"],
                "erro": resultado_agente["erro"],
            }
            renderizar_detalhes_mensagem(msg_assistente)

        st.session_state.messages.append(msg_assistente)

        # Atualiza a tela após a 1ª mensagem para trocar a tela de boas-vindas pelo cabeçalho compacto + contadores
        if eh_primeira_msg:
            st.rerun()
