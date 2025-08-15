import psycopg2
from msgraph_utils import tarefas_formatadas
from decouple import config
from datetime import datetime

def log_execucao(cursor, rotina_nome, status, mensagem, dt_inicio, dt_fim, total_registros):
    try:
        cursor.execute('''
            INSERT INTO "TIC_PLANNER_LOG_EXECUCOES" (
                rotina_nome, status, mensagem, dt_inicio, dt_fim, duracao, total_registros
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        ''', (
            rotina_nome,
            status,
            mensagem[:500],
            dt_inicio,
            dt_fim,
            dt_fim - dt_inicio,
            total_registros
        ))
    except Exception as e:
        print(f"❌ Erro ao salvar log de execução: {e}")

# --------------------- EXECUÇÃO PRINCIPAL ---------------------

dt_inicio = datetime.now()
conn = None

try:
    print("⏳ Conectando ao banco PostgreSQL...")
    conn = psycopg2.connect(
        host=config("POSTGRES_HOST"),
        port=config("POSTGRES_PORT"),
        database=config("POSTGRES_DB"),
        user=config("POSTGRES_USER"),
        password=config("POSTGRES_PASSWORD")
    )
    cursor = conn.cursor()
    print("✅ Conexão estabelecida com sucesso.")

    print("🧹 Limpando dados anteriores...")
    cursor.execute('''DELETE FROM "TIC_PLANNER_GERAL01"''')

    tarefas = tarefas_formatadas()
    print(f"📦 Coletadas {len(tarefas)} tarefas formatadas.")

    insert_query = '''
        INSERT INTO "TIC_PLANNER_GERAL01" (
        "ID", "CHECK_QTD_MARCADA", "CHECK_QTD_TOTAL", "ANOTACAO",
        "DT_VENCIMENTO", "DT_INCLUSAO", "DT_INICIO",
        "CONCLUIDO_POR", "PRIORIDADE", "EQUIPE", "CRIADO",
        "PARTICIPANTES", "BUCKET", "DESCRICAO"
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT ("ID") DO UPDATE SET
        "CHECK_QTD_MARCADA" = EXCLUDED."CHECK_QTD_MARCADA",
        "CHECK_QTD_TOTAL" = EXCLUDED."CHECK_QTD_TOTAL",
        "ANOTACAO" = EXCLUDED."ANOTACAO",
        "DT_VENCIMENTO" = EXCLUDED."DT_VENCIMENTO",
        "DT_INCLUSAO" = EXCLUDED."DT_INCLUSAO",
        "DT_INICIO" = EXCLUDED."DT_INICIO",
        "CONCLUIDO_POR" = EXCLUDED."CONCLUIDO_POR",
        "PRIORIDADE" = EXCLUDED."PRIORIDADE",
        "EQUIPE" = EXCLUDED."EQUIPE",
        "CRIADO" = EXCLUDED."CRIADO",
        "PARTICIPANTES" = EXCLUDED."PARTICIPANTES",
        "BUCKET" = EXCLUDED."BUCKET",
        "DESCRICAO" = EXCLUDED."DESCRICAO"
    '''
    for tarefa in tarefas:
        checklist = tarefa.get("checklist", [])
        qtd_total = len(checklist)
        qtd_marcada = sum(1 for item in checklist if item.get("isChecked"))

        data = (
            tarefa.get("id"),
            qtd_marcada,
            qtd_total,
            tarefa.get("description_preview", ""),
            tarefa.get("due_date"),
            tarefa.get("created_at") or tarefa.get("start_date"),
            tarefa.get("start_date"),
            tarefa.get("concluido_por"),
            tarefa.get("priority"),
            ", ".join(tarefa.get("categories", [])) or "Sem categoria",
            tarefa.get("criador"),
            ", ".join(tarefa.get("responsaveis", [])) or "Nenhum",
            tarefa.get("bucket"),
            tarefa.get("description_preview", "")
        )

        cursor.execute(insert_query, data)

    conn.commit()
    dt_fim = datetime.now()
    log_execucao(cursor, "etl_tarefas", "SUCESSO", f"{len(tarefas)} tarefas processadas.", dt_inicio, dt_fim, len(tarefas))
    conn.commit()
    print("✅ Dados inseridos na tabela unificada com sucesso.")

except Exception as e:
    dt_fim = datetime.now()
    if conn:
        cursor = conn.cursor()
        log_execucao(cursor, "etl_tarefas", "ERRO", str(e), dt_inicio, dt_fim, 0)
        conn.rollback()
    print(f"❌ Erro ao executar rotina: {e}")

finally:
    if conn:
        conn.close()
    print("🔌 Conexão com o banco encerrada.")
