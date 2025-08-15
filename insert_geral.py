# insert_geral.py

import psycopg2
from msgraph_utils import tarefas_formatadas, usuario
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
        print(f"- Erro ao salvar log de execução: {e}")

# --------------------- LÓGICA PRINCIPAL DO ETL ---------------------

def main():
    dt_inicio = datetime.now()
    conn = None
    tarefas_processadas = 0

    try:
        print("- Conectando ao banco PostgreSQL...")
        conn = psycopg2.connect(
            host=config("POSTGRES_HOST"),
            port=config("POSTGRES_PORT"),
            database=config("POSTGRES_DB"),
            user=config("POSTGRES_USER"),
            password=config("POSTGRES_PASSWORD")
        )
        cursor = conn.cursor()
        print("- Conexão estabelecida com sucesso.")
        
        print("- Limpando dados anteriores...")
        cursor.execute('''DELETE FROM task_categories;''')
        cursor.execute('''DELETE FROM task_references;''')
        cursor.execute('''DELETE FROM checklist_items;''')
        cursor.execute('''DELETE FROM task_responsaveis;''')
        cursor.execute('''DELETE FROM tasks;''')
        cursor.execute('''DELETE FROM buckets;''')
        cursor.execute('''DELETE FROM plans;''')
        cursor.execute('''DELETE FROM users;''')

        tarefas = tarefas_formatadas()
        print(f"- Coletadas {len(tarefas)} tarefas formatadas.")
        
        for tarefa in tarefas:
            try:
                plan_id = tarefa.get("plan_id")
                plan_name = tarefa.get("plan_name", f"Plan {plan_id}")
                task_id = tarefa.get("id")

                cursor.execute(
                    '''INSERT INTO plans (id, name) VALUES (%s, %s) ON CONFLICT (id) DO NOTHING''',
                    (plan_id, plan_name)
                )

                criador = tarefa.get("criador", {})
                if isinstance(criador, dict) and criador.get("id") and criador.get("id") != "Desconhecido":
                    cursor.execute(
                        '''INSERT INTO users (id, display_name) VALUES (%s, %s) ON CONFLICT (id) DO NOTHING''',
                        (criador.get("id"), criador.get("displayName"))
                    )

                concluido_por = tarefa.get("concluido_por", {})
                if isinstance(concluido_por, dict) and concluido_por.get("id") and concluido_por.get("id") != "Ninguém":
                    cursor.execute(
                        '''INSERT INTO users (id, display_name) VALUES (%s, %s) ON CONFLICT (id) DO NOTHING''',
                        (concluido_por.get("id"), concluido_por.get("displayName"))
                    )
                
                responsaveis = tarefa.get("responsaveis", [])
                for responsavel in responsaveis:
                    if isinstance(responsavel, dict) and responsavel.get("id") and responsavel.get("id") != "Nenhum":
                        cursor.execute(
                            '''INSERT INTO users (id, display_name) VALUES (%s, %s) ON CONFLICT (id) DO NOTHING''',
                            (responsavel.get("id"), responsavel.get("displayName"))
                        )

                bucket_name = tarefa.get("bucket", "Bucket não encontrado")
                cursor.execute(
                    '''SELECT id FROM buckets WHERE name = %s AND plan_id = %s''',
                    (bucket_name, plan_id)
                )
                bucket_id_result = cursor.fetchone()
                if bucket_id_result:
                    bucket_id = bucket_id_result[0]
                else:
                    cursor.execute(
                        '''INSERT INTO buckets (name, plan_id) VALUES (%s, %s) RETURNING id''',
                        (bucket_name, plan_id)
                    )
                    bucket_id = cursor.fetchone()[0]


                cursor.execute(
                    '''INSERT INTO tasks (
                        id, title, bucket_id, plan_id, criador_id, concluido_por_id,
                        start_date, due_date, completed_at, progress, priority, description_preview
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        bucket_id = EXCLUDED.bucket_id,
                        plan_id = EXCLUDED.plan_id,
                        criador_id = EXCLUDED.criador_id,
                        concluido_por_id = EXCLUDED.concluido_por_id,
                        start_date = EXCLUDED.start_date,
                        due_date = EXCLUDED.due_date,
                        completed_at = EXCLUDED.completed_at,
                        progress = EXCLUDED.progress,
                        priority = EXCLUDED.priority,
                        description_preview = EXCLUDED.description_preview
                    ''',
                    (
                        task_id,
                        tarefa.get("title", "Sem título"),
                        bucket_id,
                        plan_id,
                        criador.get("id") if criador.get("id") != "Desconhecido" else None,
                        concluido_por.get("id") if concluido_por.get("id") != "Ninguém" else None,
                        tarefa.get("start_date"),
                        tarefa.get("due_date"),
                        tarefa.get("completed_at"),
                        tarefa.get("progress"),
                        tarefa.get("priority"),
                        tarefa.get("description_preview")
                    )
                )

                categories = tarefa.get("categories", [])
                for category in categories:
                    if category:  
                        cursor.execute(
                            '''INSERT INTO task_categories (task_id, category_name) VALUES (%s, %s) ON CONFLICT (task_id, category_name) DO NOTHING''',
                            (task_id, category)
                        )
                for responsavel in responsaveis:
                    if isinstance(responsavel, dict) and responsavel.get("id") and responsavel.get("id") != "Nenhum":
                        cursor.execute(
                            '''INSERT INTO task_responsaveis (task_id, user_id) VALUES (%s, %s) ON CONFLICT (task_id, user_id) DO NOTHING''',
                            (task_id, responsavel.get("id"))
                        )

                for item in tarefa.get("checklist", []):
                    if isinstance(item, dict):
                        last_modified_by_id = item.get("lastModifiedBy", None)
                        
                        if last_modified_by_id: 
                            user_data = usuario(last_modified_by_id)
                            user_display_name = user_data.get("displayName", last_modified_by_id)
                            
                            cursor.execute(
                                '''INSERT INTO users (id, display_name) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET display_name = EXCLUDED.display_name''',
                                (last_modified_by_id, user_display_name)
                            )

                        cursor.execute(
                            '''INSERT INTO checklist_items (task_id, title, is_checked, last_modified_by_id, last_modified_datetime) VALUES (%s, %s, %s, %s, %s)''',
                            (
                                task_id,
                                item.get("title"),
                                item.get("isChecked"),
                                last_modified_by_id,
                                item.get("lastModifiedDateTime")
                            )
                        )

                for ref in tarefa.get("references", []):
                    if isinstance(ref, dict):
                        cursor.execute(
                            '''INSERT INTO task_references (task_id, alias, url) VALUES (%s, %s, %s)''',
                            (task_id, ref.get("alias"), ref.get("url"))
                        )

                tarefas_processadas += 1

            except Exception as e:
                print(f"- Erro ao processar a tarefa com ID: {tarefa.get('id') or 'N/A'}")
                print(f"Detalhes do erro: {e}")
                print(f"Tarefa que causou o erro: {tarefa}")
                continue

        conn.commit()
        dt_fim = datetime.now()
        log_execucao(cursor, "etl_tarefas_geral", "SUCESSO", f"{tarefas_processadas} tarefas processadas.", dt_inicio, dt_fim, tarefas_processadas)
        conn.commit()
        print("- Dados inseridos nas tabelas de esquema geral com sucesso.")

    except Exception as e:
        dt_fim = datetime.now()
        if conn:
            cursor = conn.cursor()
            log_execucao(cursor, "etl_tarefas_geral", "ERRO", f"Erro fatal na rotina: {e}", dt_inicio, dt_fim, tarefas_processadas)
            conn.rollback()
        print(f"- Erro fatal ao executar rotina: {e}")

    finally:
        if conn:
            conn.close()
        print("- Conexão com o banco encerrada.")

if __name__ == "__main__":
    main()