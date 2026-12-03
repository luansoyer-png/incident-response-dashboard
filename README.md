# Incident Response Dashboard

Painel web para gerenciamento de incidentes de segurança (**SOC / Incident Response**), desenvolvido com **Python (FastAPI + SQLite)**, **JavaScript**, **HTML** e **CSS**. Permite registrar incidentes, classificar gravidade, anexar evidências, acompanhar status, manter linha do tempo de ações de resposta, pesquisar/filtrar e exportar relatórios em **JSON** e **CSV**.

> **Dados de demonstração:** Ao iniciar pela primeira vez, o banco SQLite local é populado com 4 incidentes fictícios (usando domínios `.invalid` e IPs RFC 5737) para demonstração imediata.

---

## Captura de Tela

![Incident Response Dashboard](docs/screenshots/incident-response-dashboard.png)

---

## Funcionalidades

- **Cadastro de incidentes** com título, categoria, gravidade (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`), data/horário, responsável, descrição e evidências.
- **Categorias iniciais suportadas:**
  - `Phishing`
  - `Acesso não autorizado`
  - `Malware suspeito`
  - `Vazamento de dados`
  - `Tentativa de força bruta`
  - `Configuração insegura`
- **Acompanhamento de status:** `OPEN`, `INVESTIGATING`, `CONTAINED`, `RESOLVED`, `CLOSED`.
- **Linha do tempo cronológica** com registro de ações de resposta (`TRIAGE`, `ANALYSIS`, `CONTAINMENT`, `ERADICATION`, `RECOVERY`, `LESSONS_LEARNED`) e histórico automático de transições de status.
- **Pesquisa textual e filtros combinados** por categoria, gravidade e status.
- **Indicadores (KPIs)** em tempo real e **exportação de relatórios** em JSON e CSV.
- **Boas práticas de segurança:** consultas SQL parametrizadas, renderização segura de DOM (`textContent`, sem `innerHTML`) e cabeçalhos HTTP defensivos (`CSP`, `X-Content-Type-Options`, `X-Frame-Options`).

---

## Instalação e Execução

```bash
git clone https://github.com/luansoyer-png/incident-response-dashboard.git
cd incident-response-dashboard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
# Acesse http://127.0.0.1:8000
```

---

## Testes Automatizados

```bash
pytest -v
```

---

## Limitações Conhecidas

- Destinado a uso local/laboratorial; não inclui autenticação multiusuário nem controle de permissões por equipe.
- Armazena dados em SQLite local (para ambientes corporativos multi-analistas, recomenda-se PostgreSQL com trilha de auditoria assinada).

---

## Melhorias Futuras

- Autenticação RBAC (SOC N1 / N2 / IR Lead) e controle de SLA por gravidade.
- Integração com playbooks de resposta e ingestão de alertas JSON gerados pelo `soc-log-analyzer` e `phishing-detector`.
- Gráficos históricos de MTTR (Mean Time to Respond) e volume por categoria.

---

## Licença

MIT — consulte [LICENSE](LICENSE).
