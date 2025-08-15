# msgraph_utils.py

import requests
import os
import time
from typing import Dict, Any
from decouple import config
from msgraph_auth import get_access_token,cert_path
print("-Coletando dados do Microsoft Graph-")
plan_ids = config("PLAN_IDS", cast=lambda v: [s.strip() for s in v.split(",")], default='6ZMi82e6aEGx3RHymTY9jmUAGYab,HvlxSwdI5EOa7W4ocqo7iWUAHM91,K1lP7JV1Jke2ZRPvA2PU42UADswi')
if isinstance(plan_ids, str):
    plan_ids = [s.strip() for s in plan_ids.split(",")]

ACCESS_TOKEN = get_access_token()
GRAPH_URL = "https://graph.microsoft.com/v1.0"
HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Content-Type": "application/json"
}

cache: Dict[str, Any] = {}
CACHE_TTL_SECONDS = 60

def cached_get(key: str, fetch_func):
    now = time.time()
    if key in cache:
        ts, data = cache[key]
        if now - ts < CACHE_TTL_SECONDS:
            return data
    data = fetch_func()
    cache[key] = (now, data)
    return data

def get_graph(url: str):
    response = requests.get(url, headers=HEADERS,verify=cert_path)
    response.raise_for_status()
    return response.json()

def obter_plan_name(plan_id: str):
    """Obtém o nome de um plano a partir da API do Microsoft Graph."""
    url = f"{GRAPH_URL}/planner/plans/{plan_id}"
    return cached_get(f"plan_name_{plan_id}", lambda: get_graph(url).get("title", f"Plan {plan_id}"))

def listar_buckets(plan_id: str):
    url = f"{GRAPH_URL}/planner/plans/{plan_id}/buckets"
    return cached_get(f"buckets_{plan_id}", lambda: get_graph(url).get("value", []))

def listar_tasks(plan_id: str):
    url = f"{GRAPH_URL}/planner/plans/{plan_id}/tasks"
    return cached_get(f"tasks_{plan_id}", lambda: get_graph(url).get("value", []))

def detalhes_task(task_id: str):
    url = f"{GRAPH_URL}/planner/tasks/{task_id}"
    details_url = f"{GRAPH_URL}/planner/tasks/{task_id}/details"
    def fetch():
        task = get_graph(url)
        details = get_graph(details_url)
        task.update(details)
        return task
    return cached_get(f"task_{task_id}", fetch)

def usuario(user_id: str):
    url = f"{GRAPH_URL}/users/{user_id}"
    return cached_get(f"user_{user_id}", lambda: get_graph(url))

def assignees_task(task_id: str):
    task = detalhes_task(task_id)
    assignments = task.get("assignments", {})
    return [
        {
            "id": user_id,
            "displayName": usuario(user_id).get("displayName", "Desconhecido")
        }
        for user_id in assignments
    ]


def tarefas_formatadas():
    result = []

    for plan_id in plan_ids:
        plan_name = obter_plan_name(plan_id)  
        buckets = listar_buckets(plan_id) or []
        buckets_map = {b.get("id"): b.get("name", "Bucket não encontrado") for b in buckets if isinstance(b, dict)}
        tasks = listar_tasks(plan_id) or []

        for task in tasks:
            if not task or not isinstance(task, dict):
                continue
            task_id = task.get("id")
            if not task_id:
                continue
            title = task.get("title", "Sem título")
            bucket_name = buckets_map.get(task.get("bucketId", ""), "Bucket não encontrado")

            responsaveis = []
            for user_id in (task.get("assignments") or {}).keys():
                if not user_id:
                    continue
                user_data = usuario(user_id) or {}
                responsaveis.append({
                    "id": user_id,
                    "displayName": user_data.get("displayName", "Desconhecido")
                })

            created_by = task.get("createdBy") or {}
            created_by_user = created_by.get("user") or {}
            created_by_id = created_by_user.get("id")
            criador_data = usuario(created_by_id) if created_by_id else {}
            criador = {
                "id": created_by_id or "Desconhecido",
                "displayName": criador_data.get("displayName", "Desconhecido")
            }

            completed_by = task.get("completedBy") or {}
            completed_by_user = completed_by.get("user") or {}
            completed_by_id = completed_by_user.get("id")
            concluido_por_data = usuario(completed_by_id) if completed_by_id else {}
            concluido_por = {
                "id": completed_by_id or "Ninguém",
                "displayName": concluido_por_data.get("displayName", "Ninguém")
            }
            start_date = task.get("startDateTime")
            due_date = task.get("dueDateTime")
            completed_at = task.get("completedDateTime")
            progress = task.get("percentComplete", 0)
            priority = task.get("priority", "Não definido")
            categories = list((task.get("appliedCategories") or {}).keys())

            # Protege contra detalhes None ou erro na requisição
            try:
                details = get_graph(f"{GRAPH_URL}/planner/tasks/{task_id}/details") or {}
            except Exception:
                details = {}
            description = details.get("description", "")
            if description is None:
                description = ""
            checklist = details.get("checklist", {}) or {}
            references = details.get("references", {}) or {}

            checklist_items = [
                {
                    "title": item.get("title", ""),
                    "isChecked": item.get("isChecked", False),
                    "lastModifiedBy": (((item.get("lastModifiedBy") or {}).get("user") or {}).get("id") or None),
                    "lastModifiedDateTime": item.get("lastModifiedDateTime"),
                }
                for item in checklist.values() if isinstance(item, dict)
            ]

            referencias_formatadas = [
                {"alias": v.get("alias", k), "url": k} for k, v in references.items() if isinstance(v, dict)
            ] if references else []

            result.append({
                "id": task_id,
                "plan_id": plan_id,
                "plan_name": plan_name,  # Adiciona o nome do plano ao dicionário
                "title": title,
                "bucket": bucket_name,
                "responsaveis": responsaveis or ["Nenhum"],
                "criador": criador,
                "concluido_por": concluido_por,
                "start_date": start_date,
                "due_date": due_date,
                "completed_at": completed_at,
                "progress": progress,
                "priority": priority,
                "categories": categories,
                "description_preview": description[:100] + ("..." if len(description) > 100 else ""),
                "checklist_count": len(checklist),
                "checklist": checklist_items,
                "references": referencias_formatadas
            })

    return result
