"""Grava e compara as respostas dos endpoints dos 3 projetos (só biblioteca padrão).

  python3 validation/check_endpoints.py record 1    # grava validation/baseline/project-1.json
  python3 validation/check_endpoints.py compare 1   # compara com a gravação

Rode sempre contra um container recém-criado: os cenários gravam dados.

Toda chamada leva a credencial de administrador (Bearer do login e X-Admin-Token).
O código original ignora esses cabeçalhos, então a comparação mostra se, com a
credencial certa, a versão refatorada responde como antes. A recusa sem credencial
é conferida por validation/check_access.py.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

PORTS = {n: os.environ.get(f"P{n}_PORT", f"2220{n}") for n in "123"}
HEALTH = {"1": "/health", "2": "/api/admin/financial-report", "3": "/health"}
ADMIN = {"X-Admin-Token": "token-de-validacao"}
RAW = "__raw__"

produto = {"nome": "Produto Teste", "descricao": "d'água", "preco": 10.5, "estoque": 5, "categoria": "geral"}
task = {"title": "Task de teste", "description": "x", "priority": 2, "user_id": 1, "category_id": 1,
        "due_date": "2020-01-31", "tags": ["a", "b"]}
compra = {"usr": "Guilherme", "eml": "gui@fullcycle.com.br", "pwd": "senhaforte", "c_id": 2, "card": "4111222233334444"}

SCENARIOS = {
    "1": [
        ("GET", "/", None), ("GET", "/health", None),
        ("GET", "/produtos", None), ("GET", "/produtos/1", None), ("GET", "/produtos/999", None),
        ("GET", "/produtos/busca?q=Gamer", None),
        ("GET", "/produtos/busca?categoria=informatica&preco_min=100&preco_max=500", None),
        ("GET", "/produtos/busca", None), ("GET", "/produtos/busca?preco_min=abc", None),
        ("POST", "/produtos", {**produto, "descricao": "simples"}), ("POST", "/produtos", produto),
        ("POST", "/produtos", {"preco": 1, "estoque": 1}), ("POST", "/produtos", {"nome": "abc", "estoque": 1}),
        ("POST", "/produtos", {"nome": "abc", "preco": 1}), ("POST", "/produtos", {}),
        ("POST", "/produtos", {**produto, "preco": -1}), ("POST", "/produtos", {**produto, "estoque": -1}),
        ("POST", "/produtos", {**produto, "nome": "a"}), ("POST", "/produtos", {**produto, "nome": "a" * 201}),
        ("POST", "/produtos", {**produto, "categoria": "xyz"}), ("POST", "/produtos", {**produto, "preco": "caro"}),
        ("POST", "/produtos", RAW),
        ("PUT", "/produtos/2", {"nome": "Mouse Novo", "preco": 99.9, "estoque": 7, "categoria": "informatica"}),
        ("GET", "/produtos/2", None), ("PUT", "/produtos/999", produto), ("PUT", "/produtos/2", {"nome": "x"}),
        ("PUT", "/produtos/2", {"nome": "x", "preco": 1, "estoque": 1, "categoria": "fora-da-lista"}),
        ("PUT", "/produtos/2", {"nome": "x", "preco": -1, "estoque": 1}),
        ("DELETE", "/produtos/10", None), ("GET", "/produtos/10", None), ("DELETE", "/produtos/10", None),
        ("GET", "/usuarios", None), ("GET", "/usuarios/1", None), ("GET", "/usuarios/999", None),
        ("POST", "/usuarios", {"nome": "Ana", "email": "ana@email.com", "senha": "segredo1"}),
        ("POST", "/usuarios", {"nome": "Ana"}), ("POST", "/usuarios", {}),
        ("POST", "/login", {"email": "ana@email.com", "senha": "segredo1"}),
        ("POST", "/login", {"email": "admin@loja.com", "senha": "admin123"}),
        ("POST", "/login", {"email": "admin@loja.com", "senha": "errada"}),
        ("POST", "/login", {"email": "admin@loja.com"}),
        ("POST", "/login", {"email": "admin@loja.com' --", "senha": "x"}),
        ("GET", "/relatorios/vendas", None),
        ("POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 2}, {"produto_id": 3, "quantidade": 1}]}),
        ("POST", "/pedidos", {"usuario_id": 3, "itens": [{"produto_id": 6, "quantidade": 1}]}),
        ("GET", "/produtos/1", None),
        ("POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 999}]}),
        ("POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 999, "quantidade": 1}]}),
        ("POST", "/pedidos", {"usuario_id": 2, "itens": []}), ("POST", "/pedidos", {"itens": [{"produto_id": 1, "quantidade": 1}]}),
        ("POST", "/pedidos", {}),
        ("GET", "/pedidos", None), ("GET", "/pedidos/usuario/2", None), ("GET", "/pedidos/usuario/999", None),
        ("PUT", "/pedidos/1/status", {"status": "aprovado"}), ("PUT", "/pedidos/2/status", {"status": "cancelado"}),
        ("PUT", "/pedidos/1/status", {"status": "voando"}), ("PUT", "/pedidos/999/status", {"status": "enviado"}),
        ("GET", "/pedidos", None), ("GET", "/relatorios/vendas", None),
        ("DELETE", "/produtos/3", None), ("GET", "/pedidos/usuario/2", None),
        ("GET", "/nao-existe", None), ("PATCH", "/produtos/1", None),
        ("POST", "/admin/query", {"sql": "SELECT COUNT(*) AS n FROM produtos"}),
        ("POST", "/admin/query", {"sql": "SELECT COUNT(*) AS n FROM produtos"}, ADMIN),
        ("POST", "/admin/query", {"sql": ""}, ADMIN), ("POST", "/admin/query", {"sql": "SELECT * FROM nada"}, ADMIN),
        ("POST", "/admin/query", {"sql": "UPDATE produtos SET estoque = 1 WHERE id = 4"}, ADMIN),
        ("POST", "/admin/reset-db", None), ("POST", "/admin/reset-db", None, ADMIN), ("GET", "/produtos", None),
    ],
    "2": [
        ("GET", "/api/admin/financial-report", None),
        ("POST", "/api/checkout", compra), ("POST", "/api/checkout", {**compra, "c_id": 1}),
        ("POST", "/api/checkout", {"usr": "João", "eml": "joao@teste.com", "pwd": "123", "c_id": 1, "card": "5111222233334444"}),
        ("POST", "/api/checkout", {**compra, "c_id": 99}), ("POST", "/api/checkout", {"usr": "x"}),
        ("POST", "/api/checkout", {}), ("POST", "/api/checkout", {**compra, "eml": "sem-senha@x.com", "pwd": None}),
        ("POST", "/api/checkout", {**compra, "eml": "leonan@fullcycle.com.br", "c_id": "2"}),
        ("POST", "/api/checkout", RAW),
        ("GET", "/api/admin/financial-report", None),
        ("DELETE", "/api/users/1", None), ("DELETE", "/api/users/999", None), ("DELETE", "/api/users/abc", None),
        ("GET", "/api/admin/financial-report", None), ("GET", "/nao-existe", None),
        ("GET", "/api/admin/financial-report", None, ADMIN),
        # No original, cartão numérico derruba o processo: por isso fica por último.
        ("POST", "/api/checkout", {**compra, "card": 4111222233334444}),
    ],
    "3": [
        ("GET", "/", None), ("GET", "/health", None), ("GET", "/tasks", None), ("GET", "/tasks/1", None), ("GET", "/tasks/999", None),
        ("GET", "/tasks/search?q=bug", None), ("GET", "/tasks/search?status=pending&priority=1&user_id=1", None),
        ("GET", "/tasks/search", None), ("GET", "/tasks/search?priority=abc", None), ("GET", "/tasks/stats", None),
        ("POST", "/tasks", task), ("POST", "/tasks", {"title": "Mínima"}), ("POST", "/tasks", {"title": "Tag texto", "tags": "x,y"}),
        ("POST", "/tasks", {}), ("POST", "/tasks", {"description": "x"}), ("POST", "/tasks", {"title": "ab"}),
        ("POST", "/tasks", {"title": "a" * 201}), ("POST", "/tasks", {**task, "status": "x"}),
        ("POST", "/tasks", {**task, "priority": 9}), ("POST", "/tasks", {**task, "priority": "alta"}),
        ("POST", "/tasks", {**task, "user_id": 999}), ("POST", "/tasks", {**task, "category_id": 999}),
        ("POST", "/tasks", {**task, "due_date": "31/01/2020"}), ("POST", "/tasks", RAW),
        ("PUT", "/tasks/2", {"title": "Alterada", "status": "done", "priority": 5, "tags": ["z"], "due_date": None, "user_id": None}),
        ("GET", "/tasks/2", None), ("PUT", "/tasks/2", {"title": "ab"}), ("PUT", "/tasks/2", {"status": "x"}),
        ("PUT", "/tasks/2", {"priority": 0}), ("PUT", "/tasks/2", {"user_id": 999}), ("PUT", "/tasks/2", {"category_id": 999}),
        ("PUT", "/tasks/2", {"due_date": "x"}), ("PUT", "/tasks/2", {}), ("PUT", "/tasks/999", {"title": "abc"}),
        ("DELETE", "/tasks/3", None), ("DELETE", "/tasks/3", None),
        ("GET", "/users", None), ("GET", "/users/1", None), ("GET", "/users/999", None), ("GET", "/users/1/tasks", None),
        ("GET", "/users/999/tasks", None),
        ("POST", "/users", {"name": "Ana", "email": "ana@email.com", "password": "abcd1", "role": "manager"}),
        ("POST", "/users", {"name": "Ana", "email": "ana@email.com", "password": "abcd1"}),
        ("POST", "/users", {"email": "b@b.com", "password": "abcd"}), ("POST", "/users", {"name": "B", "password": "abcd"}),
        ("POST", "/users", {"name": "B", "email": "b@b.com"}), ("POST", "/users", {"name": "B", "email": "ruim", "password": "abcd"}),
        ("POST", "/users", {"name": "B", "email": "b@b.com", "password": "abc"}),
        ("POST", "/users", {"name": "B", "email": "b@b.com", "password": "abcd", "role": "rei"}), ("POST", "/users", {}),
        ("POST", "/login", {"email": "joao@email.com", "password": "1234"}), ("POST", "/login", {"email": "ana@email.com", "password": "abcd1"}),
        ("POST", "/login", {"email": "joao@email.com", "password": "x"}), ("POST", "/login", {"email": "nao@x.com", "password": "x"}),
        ("POST", "/login", {"email": "joao@email.com"}), ("POST", "/login", {}),
        ("PUT", "/users/2", {"name": "Maria S.", "email": "maria2@email.com", "password": "nova1", "role": "admin", "active": False}),
        ("POST", "/login", {"email": "maria2@email.com", "password": "nova1"}),
        ("PUT", "/users/2", {"email": "joao@email.com"}), ("PUT", "/users/2", {"email": "ruim"}), ("PUT", "/users/2", {"password": "a"}),
        ("PUT", "/users/2", {"role": "rei"}), ("PUT", "/users/2", {}), ("PUT", "/users/999", {"name": "x"}),
        ("GET", "/reports/summary", None), ("GET", "/reports/user/1", None), ("GET", "/reports/user/999", None),
        ("GET", "/categories", None), ("POST", "/categories", {"name": "Nova"}),
        ("POST", "/categories", {"name": "Cor", "description": "d", "color": "#ffffff"}), ("POST", "/categories", {"color": "#fff"}),
        ("POST", "/categories", {}), ("PUT", "/categories/1", {"name": "Back", "color": "#111111"}), ("PUT", "/categories/1", {}),
        ("PUT", "/categories/999", {"name": "x"}), ("DELETE", "/categories/2", None), ("DELETE", "/categories/2", None),
        ("DELETE", "/categories/1", None), ("GET", "/tasks", None),
        ("DELETE", "/users/1", None), ("DELETE", "/users/1", None), ("GET", "/users", None), ("GET", "/tasks/stats", None),
        ("GET", "/reports/summary", None), ("GET", "/categories", None), ("GET", "/nao-existe", None), ("PATCH", "/tasks/2", None),
    ],
}

TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(\.\d+)?")


def request(base, method, path, body, headers=None):
    data, hdrs = None, dict(headers or {})
    if body is not None:
        data = b"{json quebrado" if body == RAW else json.dumps(body).encode()
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=data, method=method, headers=hdrs)
    try:
        res = urllib.request.urlopen(req, timeout=15)
    except urllib.error.HTTPError as err:
        res = err
    text = res.read().decode()
    try:
        return res.status, json.loads(text)
    except json.JSONDecodeError:
        return res.status, text


def normalize(value):
    """Troca só o que muda com o relógio: data, hora e o atraso da task de 2020."""
    text = TIMESTAMP.sub("<data-hora>", json.dumps(value, ensure_ascii=False))
    return json.loads(re.sub(r'"days_overdue": \d{4,}', '"days_overdue": "<muitos dias>"', text))


# Antes dos cenários: login do administrador. No projeto 3, o roteiro apaga o usuário 1
# (único admin do seed), então um admin só da validação é criado no começo, nas duas versões.
SETUP = {
    "1": [("login", "/login", {"email": "admin@loja.com", "senha": "admin123"})],
    "2": [],
    "3": [
        ("login", "/login", {"email": "joao@email.com", "password": "1234"}),
        ("call", "/users", {"name": "Validador", "email": "validador@email.com", "password": "valida1", "role": "admin"}),
        ("login", "/login", {"email": "validador@email.com", "password": "valida1"}),
    ],
}


def find_token(value):
    if isinstance(value, dict):
        token = value.get("token")
        if isinstance(token, str) and not token.startswith("fake-jwt"):
            return token
        return next((t for t in map(find_token, value.values()) if t), None)
    return None


def admin_headers(base, project):
    headers = dict(ADMIN)
    for kind, path, body in SETUP[project]:
        status, out = request(base, "POST", path, body, headers)
        if kind == "login":
            token = find_token(out)
            if token:
                headers["Authorization"] = f"Bearer {token}"
            elif status != 200:
                sys.exit(f"login de {body['email']} falhou: {status} {out}")
        elif status not in (200, 201):
            sys.exit(f"preparação {path} falhou: {status} {out}")
    return headers


def wait_until_up(base, project):
    for _ in range(120):
        try:
            request(base, "GET", HEALTH[project], None)
            return
        except OSError:
            time.sleep(1)
    sys.exit("a aplicação não subiu em 120s")


def run(project):
    base = f"http://127.0.0.1:{PORTS[project]}"
    wait_until_up(base, project)
    auth = admin_headers(base, project)
    results = []
    for method, path, body, *rest in SCENARIOS[project]:
        headers = rest[0] if rest else None
        try:
            status, out = request(base, method, path, body, auth)
        except OSError:
            status, out = 0, "conexão derrubada: o processo caiu"
        shown = body if body != RAW else "<json inválido>"
        results.append({"request": f"{method} {path}", "admin": bool(headers), "body": shown,
                        "status": status, "response": normalize(out)})
    return results


def canonical(value):
    """Relatório financeiro do projeto 2: o original devolve cursos e alunos em ordem aleatória
    (consultas paralelas do sqlite3), então a comparação ordena os dois lados."""
    if isinstance(value, list) and value and all(isinstance(v, dict) and "course" in v for v in value):
        return sorted(({**v, "students": sorted(v.get("students") or [], key=json.dumps)} for v in value),
                      key=lambda v: v["course"])
    return value


def diff(a, b, where=""):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for key in sorted(a.keys() | b.keys()):
            here = f"{where}.{key}"
            if key not in b:
                out.append(f"removido {here} (era {a[key]!r})")
            elif key not in a:
                out.append(f"novo {here} = {b[key]!r}")
            else:
                out += diff(a[key], b[key], here)
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in diff(x, y, f"{where}[{i}]")]
    return [] if a == b and type(a) is type(b) else [f"{where or 'corpo'}: {str(a)[:160]!r} -> {str(b)[:160]!r}"]


def main():
    mode, project = sys.argv[1], sys.argv[2]
    path = Path(__file__).parent / "baseline" / f"project-{project}.json"
    current = run(project)
    if mode == "record":
        path.write_text(json.dumps(current, ensure_ascii=False, indent=1) + "\n")
        print(f"{len(current)} respostas gravadas em {path}")
        return
    baseline = json.loads(path.read_text())
    assert len(baseline) == len(current), "cenários mudaram: grave a linha de base de novo"
    same = 0
    for n, (old, new) in enumerate(zip(baseline, current), 1):
        changes = diff(canonical(old["response"]), canonical(new["response"]))
        if old["status"] != new["status"]:
            changes.insert(0, f"status {old['status']} -> {new['status']}")
        if not changes:
            same += 1
            continue
        print(f"#{n} {new['request']}{' [admin]' if new['admin'] else ''} {str(new['body'])[:110]}")
        for change in changes:
            print("    " + change)
    print(f"projeto {project}: {same}/{len(current)} respostas idênticas, {len(current) - same} com diferença")


if __name__ == "__main__":
    main()
