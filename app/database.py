"""SQLite database initialization and fictitious SOC seed data."""

import sqlite3
from pathlib import Path
from typing import Optional

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "incidents.db"

CATEGORIES = [
    "Phishing",
    "Acesso não autorizado",
    "Malware suspeito",
    "Vazamento de dados",
    "Tentativa de força bruta",
    "Configuração insegura",
]

SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
STATUSES = ["OPEN", "INVESTIGATING", "CONTAINED", "RESOLVED", "CLOSED"]


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    target = Path(db_path or DEFAULT_DB_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Optional[Path] = None, seed_demo: bool = True) -> None:
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'OPEN',
                occurred_at TEXT NOT NULL,
                assignee TEXT NOT NULL,
                description TEXT NOT NULL,
                evidence TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS timeline_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id INTEGER NOT NULL,
                action_type TEXT NOT NULL,
                author TEXT NOT NULL,
                notes TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
            );
            """
        )

        count = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
        if seed_demo and count == 0:
            _seed_demo_data(conn)
        conn.commit()
    finally:
        conn.close()


def _seed_demo_data(conn: sqlite3.Connection) -> None:
    demo_incidents = [
        (
            "INC-2026-0001",
            "Campanha de Phishing direcionada ao setor financeiro",
            "Phishing",
            "HIGH",
            "INVESTIGATING",
            "2026-12-02T09:15",
            "Ana Costa (SOC N1)",
            "Múltiplos colaboradores receberam e-mail falso simulando boleto vencido com link para domínio recém-registrado.",
            "Header SPF=fail; domínio remetente alertas-fatura.invalid; 4 e-mails colocados em quarentena.",
        ),
        (
            "INC-2026-0002",
            "Rajada de força bruta SSH contra servidor de homologação",
            "Tentativa de força bruta",
            "CRITICAL",
            "CONTAINED",
            "2026-12-02T03:20",
            "Luan Matos (SOC N1)",
            "Mais de 120 tentativas de login SSH em 3 minutos a partir do IP fictício 198.51.100.24 visando contas privilegiadas.",
            "Log auth.log linhas 1021-1145; contas root/backup visadas; acesso externo temporariamente restringido.",
        ),
        (
            "INC-2026-0003",
            "Bucket de armazenamento de testes com leitura pública",
            "Configuração insegura",
            "MEDIUM",
            "RESOLVED",
            "2026-12-01T16:40",
            "Carlos Silva (AppSec)",
            "Verificação de postura identificou diretório de arquivos estáticos de homologação sem restrição de ACL.",
            "Apenas arquivos fictícios de teste presentes; política privada reaplicada e validada.",
        ),
        (
            "INC-2026-0004",
            "Execução de script PowerShell ofuscado em estação de laboratório",
            "Malware suspeito",
            "HIGH",
            "OPEN",
            "2026-12-02T14:05",
            "Marina Rocha (IR N2)",
            "Alerta EDR sinalizou execução de comando PowerShell codificado em Base64 fora do padrão operacional.",
            "Host: LAB-WKS-09; SHA-256 coletado para triagem offline; estação isolada na VLAN de contenção.",
        ),
    ]

    for row in demo_incidents:
        cur = conn.execute(
            """
            INSERT INTO incidents (code, title, category, severity, status, occurred_at, assignee, description, evidence)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            row,
        )
        inc_id = cur.lastrowid
        conn.execute(
            """
            INSERT INTO timeline_events (incident_id, action_type, author, notes)
            VALUES (?, ?, ?, ?)
            """,
            (inc_id, "TRIAGE", row[6], f"Incidente registrado na categoria '{row[2]}' com gravidade {row[3]}."),
        )

    # Extra timeline entries for richer demonstration
    conn.execute(
        """
        INSERT INTO timeline_events (incident_id, action_type, author, notes)
        VALUES (2, 'CONTAINMENT', 'Luan Matos (SOC N1)', 'Regra de firewall ajustada via change control para restringir SSH apenas à VPN corporativa.')
        """
    )
    conn.execute(
        """
        INSERT INTO timeline_events (incident_id, action_type, author, notes)
        VALUES (1, 'ANALYSIS', 'Ana Costa (SOC N1)', 'Análise estática do EML confirmou link disfarçado e anexo .pdf.exe bloqueado pelo gateway.')
        """
    )
