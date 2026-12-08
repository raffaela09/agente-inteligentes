"""
=============================================================================
app.py — Pessoa 3 (Rafa): Interface Gráfica e Integração com o Agente
=============================================================================
Interface Web construída em Streamlit para a Clínica Vitalis.

Responsabilidades deste arquivo:
  1) Configurar a página e o tema visual (paleta rose, ícones Material + SVG)
  2) Integrar o chat com a função `responder_usuario(mensagem, historico)` do
     arquivo `agent.py` (Pessoa 1), tratando erros sem quebrar a tela
  3) Manter o histórico da conversa no `st.session_state`
  4) Exibir a barra lateral (navegação, status do agente, testes rápidos e
     resumo da sessão) e os badges/detalhes das ferramentas acionadas
=============================================================================
"""

import importlib  # carrega o agent.py dinamicamente sem quebrar se faltar algo
import inspect    # verifica quantos parametros a funcao do agent.py aceita
from typing import Any

import streamlit as st


# =============================================================================
# 1. CONFIGURAÇÃO DA PÁGINA E DESIGN SYSTEM (CSS + FONTE)
# =============================================================================
# Define título da aba do navegador, ícone vetorial e layout amplo (wide)
st.set_page_config(
    page_title="Clínica Vitalis • Triagem & Agendamento",
    page_icon=":material/local_hospital:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Injeta CSS customizado para deixar a interface com identidade própria (paleta rose)
# e substituir o visual padrão do Streamlit por um estilo mais limpo e moderno.
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
        }

        /* Esconde elementos padrão desnecessários do Streamlit e melhora o espaçamento */
        header[data-testid="stHeader"] {
            background: transparent !important;
        }
        #MainMenu, footer, .stDeployButton {
            visibility: hidden;
        }
        .block-container {
            padding-top: 2rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1060px !important;
        }

        /* Brilho ambiente suave em tons de rosa no topo da área principal */
        [data-testid="stAppViewContainer"] {
            background-image:
                radial-gradient(ellipse 75% 38% at 50% -12%, rgba(236, 72, 153, 0.14), transparent 70%),
                radial-gradient(ellipse 45% 30% at 88% 8%, rgba(251, 113, 133, 0.09), transparent 65%);
        }

        /* ================= SIDEBAR PREMIUM ================= */
        section[data-testid="stSidebar"] {
            background-image: linear-gradient(
                180deg,
                rgba(236, 72, 153, 0.08) 0%,
                rgba(244, 63, 94, 0.02) 40%,
                transparent 100%
            );
            border-right: 1px solid rgba(244, 114, 182, 0.18);
        }
        section[data-testid="stSidebar"] div[data-testid="stSidebarUserContent"] {
            padding-top: 0.75rem !important;
        }
        /* Ritmo vertical limpo sem sobreposição de containers */
        section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            gap: 0.55rem !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"],
        section[data-testid="stSidebar"] div[data-testid="stMarkdown"] {
            margin-bottom: 0 !important;
        }
        section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            margin: 0 !important;
        }

        /* Bloco unificado: Marca + Status (evita qualquer colisão entre os dois) */
        .sidebar-top-card {
            display: flex;
            flex-direction: column;
            gap: 10px;
            padding: 0.9rem;
            border-radius: 16px;
            background: linear-gradient(145deg, rgba(236, 72, 153, 0.14), rgba(251, 113, 133, 0.06));
            border: 1px solid rgba(244, 114, 182, 0.28);
            box-shadow: 0 8px 24px rgba(219, 39, 119, 0.08);
        }
        .sidebar-brand-row {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .sidebar-logo {
            width: 40px;
            height: 40px;
            border-radius: 11px;
            background: linear-gradient(135deg, #db2777, #f43f5e);
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            box-shadow: 0 5px 14px rgba(219, 39, 119, 0.34);
        }
        .sidebar-brand-title {
            font-size: 1.05rem;
            font-weight: 800;
            letter-spacing: -0.3px;
            line-height: 1.15;
        }
        .sidebar-brand-sub {
            font-size: 0.73rem;
            opacity: 0.72;
            margin-top: 2px;
        }

        /* Selo de status com ponto pulsante */
        @keyframes pulseGlow {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.45; transform: scale(1.22); }
        }
        .status-chip {
            display: flex;
            align-items: center;
            gap: 7px;
            padding: 0.36rem 0.7rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            line-height: 1.2;
        }
        .status-chip.online {
            background: rgba(16, 185, 129, 0.12);
            border: 1px solid rgba(16, 185, 129, 0.30);
            color: #10b981;
        }
        .status-chip.sim {
            background: rgba(245, 158, 11, 0.12);
            border: 1px solid rgba(245, 158, 11, 0.30);
            color: #d97706;
        }
        .status-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: currentColor;
            box-shadow: 0 0 8px currentColor;
            animation: pulseGlow 2.2s infinite ease-in-out;
            flex-shrink: 0;
        }

        /* Rótulos discretos de seção (usa padding, nunca margin negativa/alta que corta) */
        .sidebar-label {
            font-size: 0.67rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.10em;
            opacity: 0.52;
            padding: 0.45rem 0 0.05rem 0.3rem;
            line-height: 1.2;
        }

        /* Divisória suave na sidebar */
        .sidebar-divider {
            height: 1px;
            background: linear-gradient(90deg, transparent, rgba(244, 114, 182, 0.28), transparent);
            padding: 0;
        }

        /* Navegação alinhada à ESQUERDA (atingindo inclusive os wrappers internos do Streamlit 1.68) */
        section[data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"],
        section[data-testid="stSidebar"] button[data-testid^="stBaseButton-primary"] {
            justify-content: flex-start !important;
            text-align: left !important;
            border-radius: 11px !important;
            padding: 0.55rem 0.85rem !important;
            font-size: 0.85rem !important;
            font-weight: 500 !important;
            transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }
        section[data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"] > div,
        section[data-testid="stSidebar"] button[data-testid^="stBaseButton-primary"] > div,
        section[data-testid="stSidebar"] button[data-testid^="stBaseButton-"] span[data-has-shortcut] {
            justify-content: flex-start !important;
            text-align: left !important;
            width: 100% !important;
        }
        section[data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"] {
            background: transparent !important;
            border: 1px solid transparent !important;
        }
        section[data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"]:hover {
            background: rgba(236, 72, 153, 0.11) !important;
            border-color: rgba(244, 114, 182, 0.28) !important;
            color: #db2777 !important;
            transform: translateX(3px);
        }
        section[data-testid="stSidebar"] button[data-testid^="stBaseButton-primary"] {
            background: linear-gradient(135deg, #db2777, #f43f5e) !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            color: #ffffff !important;
            font-weight: 600 !important;
            box-shadow: 0 6px 16px rgba(219, 39, 119, 0.28) !important;
        }

        /* Botão "Nova Conversa" no rodapé com borda discreta própria */
        section[data-testid="stSidebar"] .st-key-btn_limpar button {
            border: 1px solid rgba(244, 114, 182, 0.32) !important;
            background: rgba(236, 72, 153, 0.05) !important;
            justify-content: center !important;
        }
        section[data-testid="stSidebar"] .st-key-btn_limpar button > div,
        section[data-testid="stSidebar"] .st-key-btn_limpar button span[data-has-shortcut] {
            justify-content: center !important;
        }
        section[data-testid="stSidebar"] .st-key-btn_limpar button:hover {
            transform: none !important;
            background: rgba(236, 72, 153, 0.14) !important;
            border-color: rgba(236, 72, 153, 0.55) !important;
        }

        /* Expander de testes rápidos na sidebar com visual rose limpo */
        section[data-testid="stSidebar"] div[data-testid="stExpander"] details {
            border-radius: 12px !important;
            border: 1px solid rgba(244, 114, 182, 0.24) !important;
            background: rgba(236, 72, 153, 0.04) !important;
            overflow: hidden;
        }
        section[data-testid="stSidebar"] div[data-testid="stExpander"] summary {
            background: transparent !important;
            font-size: 0.84rem !important;
            font-weight: 600 !important;
            padding: 0.6rem 0.8rem !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stExpander"] summary:hover {
            background: rgba(236, 72, 153, 0.08) !important;
            color: #db2777 !important;
        }

        /* Card unificado de métricas da sessão na sidebar */
        .session-panel {
            padding: 0.8rem 0.85rem;
            border-radius: 14px;
            background: linear-gradient(180deg, rgba(236, 72, 153, 0.08), rgba(244, 114, 182, 0.03));
            border: 1px solid rgba(244, 114, 182, 0.22);
        }
        .session-panel-head {
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            opacity: 0.62;
            margin-bottom: 0.55rem;
        }
        .session-stats {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
        }
        .stat-box {
            padding: 0.55rem 0.6rem;
            border-radius: 10px;
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(244, 114, 182, 0.16);
        }
        .stat-val {
            font-size: 1.18rem;
            font-weight: 800;
            color: #ec4899;
            line-height: 1.1;
        }
        .stat-lbl {
            font-size: 0.69rem;
            opacity: 0.68;
            margin-top: 3px;
        }

        /* ================= ÁREA PRINCIPAL ================= */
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

        /* Cabeçalho compacto exibido quando a conversa já começou */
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

        /* Banner de aviso ético da triagem (SAMU 192) */
        .triage-notice {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 0.65rem 0.95rem;
            border-radius: 11px;
            background: rgba(245, 158, 11, 0.08);
            border: 1px solid rgba(245, 158, 11, 0.24);
            border-left: 3.5px solid #f59e0b;
            font-size: 0.82rem;
            margin-bottom: 1.1rem;
        }

        /* Cards 2x2 clicáveis da tela de boas-vindas (com quebra de linha real sem "...") */
        div[data-testid="stHorizontalBlock"] button[data-testid^="stBaseButton-secondary"] {
            height: auto !important;
            min-height: 82px !important;
            padding: 0.9rem 1rem !important;
            border-radius: 14px !important;
            text-align: left !important;
            justify-content: flex-start !important;
            align-items: flex-start !important;
            background: rgba(236, 72, 153, 0.03) !important;
            border: 1px solid rgba(244, 114, 182, 0.22) !important;
            transition: all 0.22s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }
        div[data-testid="stHorizontalBlock"] button[data-testid^="stBaseButton-secondary"] > div,
        div[data-testid="stHorizontalBlock"] button[data-testid^="stBaseButton-secondary"] span[data-has-shortcut],
        div[data-testid="stHorizontalBlock"] button[data-testid^="stBaseButton-secondary"] p {
            justify-content: flex-start !important;
            text-align: left !important;
            white-space: pre-wrap !important;
            overflow: visible !important;
            text-overflow: unset !important;
            line-height: 1.45 !important;
        }
        div[data-testid="stHorizontalBlock"] button[data-testid^="stBaseButton-secondary"]:hover {
            border-color: rgba(236, 72, 153, 0.65) !important;
            background: linear-gradient(135deg, rgba(236, 72, 153, 0.12), rgba(251, 113, 133, 0.08)) !important;
            transform: translateY(-2px);
            box-shadow: 0 8px 22px rgba(219, 39, 119, 0.16) !important;
        }

        /* Balões de chat com borda suave */
        div[data-testid="stChatMessage"] {
            padding: 1rem 1.15rem !important;
            border-radius: 14px !important;
            border: 1px solid rgba(244, 114, 182, 0.18) !important;
            background: rgba(236, 72, 153, 0.03) !important;
            margin-bottom: 0.75rem !important;
        }

        /* Pills visuais das ferramentas (@tool) acionadas na resposta */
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

        /* Cards informativos das abas Especialidades e Sobre o Agente */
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

# Ícones vetoriais SVG em linha única (evitam que o parser Markdown trate como código)
SVG_LOGO_CLINICA = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6v12M6 12h12"/><rect x="3" y="3" width="18" height="18" rx="4"/></svg>'
SVG_STETHOSCOPE = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#ec4899" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3"/><path d="M8 15v1a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6v-4"/><circle cx="20" cy="10" r="2"/></svg>'
SVG_PULSE = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#ec4899" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>'
SVG_ALERT = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>'
SVG_WRENCH_MINI = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>'


#integracao com o agente
def _conectar_agente():
    """
    Tenta importar a função `responder_usuario` do arquivo `agent.py`.
    Retorna uma tupla (funcao, status_conexao) para o frontend saber se:
      - 'conectado': agent.py e tools.py estão prontos e integrados
      - 'aguardando_tools': agent.py já existe, mas tools.py ainda não exporta TOOLS
      - 'aguardando_agent': agent.py ainda não tem a função principal
    """
    try:
        modulo_agent = importlib.import_module("agent")
    except ImportError as err:
        if "tools" in str(err).lower():
            return None, "aguardando_tools"
        return None, "aguardando_agent"
    except Exception:
        return None, "aguardando_agent"

    #prioriza o contrato oficial `responder_usuario` definido no agent.py
    for nome in ("responder_usuario", "executar_agente", "perguntar_agente", "chat"):
        fn = getattr(modulo_agent, nome, None)
        if callable(fn):
            return fn, "conectado"
    return None, "aguardando_agent"


def _normalizar_retorno_agente(resultado: Any) -> dict[str, Any]:
    """
    Garante que o retorno do agente tenha sempre o formato esperado pela tela:
      {"resposta": str, "tools_usadas": list[str], "erro": bool}
    """
    if isinstance(resultado, dict):
        texto = resultado.get("resposta") or resultado.get("output") or resultado.get("content") or ""
        if not texto and isinstance(resultado.get("messages"), list) and resultado["messages"]:
            ultima = resultado["messages"][-1]
            texto = getattr(ultima, "content", str(ultima))

        # Lê `ferramentas_usadas` (padrão do agent.py) ou nomes alternativos
        tools_brutas = (
            resultado.get("ferramentas_usadas")
            or resultado.get("tools_usadas")
            or resultado.get("tools")
            or []
        )
        tools_formatadas = [
            f"{item.get('nome') or item.get('name')}({item.get('argumentos') or item.get('args')})"
            if isinstance(item, dict)
            else str(item)
            for item in tools_brutas
        ]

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
    """
    Fallback usado apenas enquanto `tools.py` ainda não foi preenchido,
    permitindo testar todos os botões e o layout do chat sem travar a tela.
    """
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

    #saudações ou mensagens curtas de teste na simulação provisória
    if any(p in msg_lower for p in ("oi", "olá", "ola", "bom dia", "boa tarde", "boa noite", "teste", "testando", "tudo bem")):
        return {
            "resposta": (
                "Olá! Bem-vindo(a) à recepção da **Clínica Vitalis**. "
                "*(Aviso: estou no modo de simulação aguardando o `tools.py` para conectar na Groq.)*\n\n"
                "Você pode testar relatando um **sintoma** (ex: dor de cabeça, febre), pedindo para "
                "**agendar uma consulta**, solicitando um **orçamento** ou informando seu **CEP**."
            ),
            "tools_usadas": [],
            "erro": False,
        }

    #se mencionar sintomas ou pedir horários/triagem
    if any(p in msg_lower for p in ("dor", "febre", "sintoma", "triagem", "horário", "horario", "médico", "medico", "especialidade", "tosse", "alergia")):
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

    return {
        "resposta": (
            "Entendi! No momento estou operando em **modo de simulação** (aguardando o arquivo `tools.py` "
            "para ativar o agente real da Groq).\n\n"
            "Para testar os fluxos da clínica, tente perguntar sobre **sintomas/horários**, "
            "**agendamento**, **orçamento** ou **consulta de CEP**."
        ),
        "tools_usadas": [],
        "erro": False,
    }


def consultar_agente(mensagem: str, historico: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Chama o `agent.py` passando a mensagem atual e o histórico da conversa.
    Envolve a chamada em `try/except` para exibir erros amigáveis na interface.
    """
    fn_agente, _status = _conectar_agente()
    if fn_agente is None:
        return _resposta_simulacao_local(mensagem)

    # Envia apenas `role` e `content` no formato esperado por `montar_historico` do agent.py
    historico_limpo = [
        {"role": m["role"], "content": m["content"]}
        for m in historico
        if m.get("role") in ("user", "assistant") and m.get("content")
    ]

    try:
        qtd_params = len(inspect.signature(fn_agente).parameters)
        bruto = fn_agente(mensagem, historico_limpo) if qtd_params >= 2 else fn_agente(mensagem)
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



# 3. ESTADO DA SESSÃO (SESSION STATE)
# Usamos `st.session_state` para guardar múltiplas conversas isoladas por sessão.
# Decisão técnica: por se tratar de triagem clínica sem tela de login, manter o
# histórico na sessão do navegador garante privacidade (um paciente não vê o
# atendimento do outro no deploy público do Render).
if "conversas" not in st.session_state:
    st.session_state.conversas = {
        "chat_1": {"titulo": "Atendimento atual", "mensagens": []}
    }

if "conversa_ativa_id" not in st.session_state:
    st.session_state.conversa_ativa_id = "chat_1"

if "contador_chats" not in st.session_state:
    st.session_state.contador_chats = 1

if "prompt_atalho" not in st.session_state:
    st.session_state.prompt_atalho = None

if "pagina_ativa" not in st.session_state:
    st.session_state.pagina_ativa = "chat"


def _obter_mensagens_ativas() -> list[dict[str, Any]]:
    """Retorna a lista de mensagens da conversa atualmente selecionada."""
    return st.session_state.conversas[st.session_state.conversa_ativa_id]["mensagens"]


def _criar_nova_conversa() -> None:
    """Salva a conversa atual no histórico da sessão e abre um novo atendimento limpo."""
    if not _obter_mensagens_ativas():
        # Se a conversa atual ainda está vazia, apenas permanece nela
        st.session_state.pagina_ativa = "chat"
        return

    st.session_state.contador_chats += 1
    novo_id = f"chat_{st.session_state.contador_chats}"
    st.session_state.conversas[novo_id] = {"titulo": "Atendimento atual", "mensagens": []}
    st.session_state.conversa_ativa_id = novo_id
    st.session_state.prompt_atalho = None
    st.session_state.pagina_ativa = "chat"



# 4. BARRA LATERAL (SIDEBAR)
_fn_atual, status_conexao = _conectar_agente()
mensagens_ativas = _obter_mensagens_ativas()
total_interacoes = sum(1 for m in mensagens_ativas if m["role"] == "user")
total_tools = sum(len(m.get("tools_usadas") or []) for m in mensagens_ativas)

with st.sidebar:
    # Define o selo dinâmico de status conforme o estado da integração
    if status_conexao == "conectado":
        chip_status_html = '<div class="status-chip online"><span class="status-dot"></span>Agente Conectado • Groq</div>'
    elif status_conexao == "aguardando_tools":
        chip_status_html = '<div class="status-chip sim"><span class="status-dot"></span>agent.py pronto • Falta tools.py</div>'
    else:
        chip_status_html = '<div class="status-chip sim"><span class="status-dot"></span>Modo Simulação ativo</div>'

    # Card unificado no topo: Marca + Status dentro do mesmo container (zero sobreposição)
    st.markdown(
        f'<div class="sidebar-top-card">'
        f'<div class="sidebar-brand-row">'
        f'<div class="sidebar-logo">{SVG_LOGO_CLINICA}</div>'
        f'<div><div class="sidebar-brand-title">Clínica Vitalis</div>'
        f'<div class="sidebar-brand-sub">Triagem & Agendamento</div></div>'
        f'</div>'
        f'{chip_status_html}'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Menu principal de navegação entre as 3 telas da interface
    st.markdown('<div class="sidebar-label">Menu</div>', unsafe_allow_html=True)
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

    st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

    # Atalhos de demonstração agrupados num expander limpo (evita poluição visual na sidebar)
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

    with st.expander("Testes Rápidos", icon=":material/bolt:", expanded=False):
        for idx, (rotulo, icone, texto_exemplo) in enumerate(atalhos_sidebar):
            if st.button(rotulo, icon=icone, use_container_width=True, key=f"side_ex_{idx}"):
                st.session_state.pagina_ativa = "chat"
                st.session_state.prompt_atalho = texto_exemplo
                st.rerun()

    # Histórico de conversas salvas na sessão atual (permite alternar entre atendimentos)
    conversas_com_msg = [
        (cid, dados)
        for cid, dados in reversed(list(st.session_state.conversas.items()))
        if dados["mensagens"]
    ]
    with st.expander(f"Conversas ({len(conversas_com_msg)})", icon=":material/history:", expanded=False):
        if not conversas_com_msg:
            st.caption("Suas conversas desta sessão aparecerão aqui.")
        else:
            for cid, dados in conversas_com_msg[:8]:
                ativo = cid == st.session_state.conversa_ativa_id
                tipo_hist = "primary" if ativo else "secondary"
                if st.button(
                    dados["titulo"],
                    icon=":material/chat_bubble_outline:",
                    type=tipo_hist,
                    use_container_width=True,
                    key=f"hist_{cid}",
                ):
                    st.session_state.conversa_ativa_id = cid
                    st.session_state.pagina_ativa = "chat"
                    st.rerun()

    # Painel compacto com contadores em tempo real da conversa ativa
    st.markdown(
        f'<div class="session-panel">'
        f'<div class="session-panel-head">Resumo da Sessão</div>'
        f'<div class="session-stats">'
        f'<div class="stat-box"><div class="stat-val">{total_interacoes}</div><div class="stat-lbl">Solicitações</div></div>'
        f'<div class="stat-box"><div class="stat-val">{total_tools}</div><div class="stat-lbl">Tools usadas</div></div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    # Salva a conversa atual no histórico da sessão e inicia um novo chat limpo
    if st.button("Nova Conversa", icon=":material/add_comment:", use_container_width=True, key="btn_limpar"):
        _criar_nova_conversa()
        st.rerun()


# =============================================================================
# 5. COMPONENTES AUXILIARES DE EXIBIÇÃO
# =============================================================================
def renderizar_detalhes_mensagem(msg: dict[str, Any]) -> None:
    """Renderiza o texto da mensagem, alertas de erro tratado e o rastro das tools usadas."""
    if msg.get("erro"):
        st.error(msg["content"], icon=":material/error_outline:")
    else:
        st.markdown(msg["content"])

    # Se o agente acionou alguma ferramenta nessa resposta, exibe pills + expander técnico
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


# =============================================================================
# 6. RENDERIZAÇÃO DAS TELAS (ESPECIALIDADES, ARQUITETURA E CHAT)
# =============================================================================
if st.session_state.pagina_ativa == "especialidades":
    # Tela informativa com as 4 especialidades atendidas pelo agente
    st.markdown(
        f'<div class="chat-topbar">'
        f'<div class="chat-topbar-left">'
        f'<div class="chat-topbar-icon">{SVG_STETHOSCOPE}</div>'
        f'<div><h2>Especialidades da Clínica</h2><span>Áreas atendidas para triagem inicial e agendamento automatizado</span></div>'
        f'</div><div class="topbar-badge">4 Especialidades</div></div>',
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
                f'<div class="feature-card">'
                f'<div class="feature-card-tag">{tag}</div>'
                f'<h4>{titulo}</h4><p>{desc}</p></div>',
                unsafe_allow_html=True,
            )

elif st.session_state.pagina_ativa == "arquitetura":
    # Tela explicando visualmente as 4 camadas do projeto (útil na apresentação)
    st.markdown(
        f'<div class="chat-topbar">'
        f'<div class="chat-topbar-left">'
        f'<div class="chat-topbar-icon">{SVG_STETHOSCOPE}</div>'
        f'<div><h2>Arquitetura do Agente Inteligente</h2><span>Fluxo integrado entre interface Streamlit, LangChain, Groq e ferramentas clínicas</span></div>'
        f'</div><div class="topbar-badge">LangChain + Groq</div></div>',
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            '<div class="feature-card">'
            '<div class="feature-card-tag">Camada 1 • Núcleo IA</div>'
            '<h4>Agente e Prompt (agent.py)</h4>'
            '<p>Orquestra o modelo LLM na Groq via LangChain, aplicando instruções de triagem clínica, memória de sessão e tratamento de exceções.</p></div>'
            '<div class="feature-card">'
            '<div class="feature-card-tag">Camada 3 • Experiência do Usuário</div>'
            '<h4>Interface Gráfica (app.py)</h4>'
            '<p>Aplicação interativa em Streamlit com histórico em sessão, atalhos de teste e exibição transparente das ferramentas chamadas pelo modelo.</p></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            '<div class="feature-card">'
            '<div class="feature-card-tag">Camada 2 • Ações e Dados</div>'
            '<h4>Ferramentas @tool (tools.py)</h4>'
            '<p>5 ferramentas integradas: triagem_prioridade, consultar_horarios_disponiveis, agendar_consulta, estimar_orcamento e buscar_endereco_por_cep.</p></div>'
            '<div class="feature-card">'
            '<div class="feature-card-tag">Camada 4 • Publicação</div>'
            '<h4>Segurança e Deploy</h4>'
            '<p>Chaves isoladas em variáveis de ambiente (.env / Render), garantindo publicação segura na Web e execução local reproduzível.</p></div>',
            unsafe_allow_html=True,
        )

else:
    # Tela Principal: Atendimento & Triagem
    if not mensagens_ativas:
        # Estado inicial (sem mensagens): exibe boas-vindas centralizadas e cards 2x2 clicáveis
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
        for idx, (col, (texto_card, icone_card, prompt_card)) in enumerate(
            zip([row1_c1, row1_c2, row2_c1, row2_c2], cards_inicio)
        ):
            with col:
                if st.button(texto_card, icon=icone_card, use_container_width=True, key=f"starter_{idx}"):
                    st.session_state.prompt_atalho = prompt_card
                    st.rerun()
    else:
        # Estado ativo (conversa em andamento): cabeçalho compacto + histórico de mensagens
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

        for mensagem_salva in mensagens_ativas:
            icone_avatar = ":material/person:" if mensagem_salva["role"] == "user" else ":material/medical_services:"
            with st.chat_message(mensagem_salva["role"], avatar=icone_avatar):
                renderizar_detalhes_mensagem(mensagem_salva)

    # Barra de entrada fixa no rodapé (aceita digitação ou clique nos botões de atalho)
    entrada_digitada = st.chat_input("Descreva seus sintomas, consulte horários, valores ou informe seu CEP...")
    entrada_final = entrada_digitada or st.session_state.prompt_atalho

    if st.session_state.prompt_atalho:
        st.session_state.prompt_atalho = None

    if entrada_final:
        eh_primeira_msg = len(mensagens_ativas) == 0

        # Define automaticamente um título curto para a conversa no histórico da sidebar
        if eh_primeira_msg:
            resumo_titulo = entrada_final.strip()
            if len(resumo_titulo) > 28:
                resumo_titulo = resumo_titulo[:28].rstrip() + "..."
            st.session_state.conversas[st.session_state.conversa_ativa_id]["titulo"] = resumo_titulo

        # Exibe imediatamente a mensagem enviada pelo usuário
        with st.chat_message("user", avatar=":material/person:"):
            st.markdown(entrada_final)

        historico_anterior = list(mensagens_ativas)
        mensagens_ativas.append(
            {"role": "user", "content": entrada_final, "tools_usadas": [], "erro": False}
        )

        # Chama o agente com spinner de feedback visual e exibe a resposta + tools acionadas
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

        mensagens_ativas.append(msg_assistente)

        # Atualiza a tela após a 1ª mensagem para atualizar o cabeçalho, o histórico na sidebar e os contadores
        if eh_primeira_msg:
            st.rerun()
