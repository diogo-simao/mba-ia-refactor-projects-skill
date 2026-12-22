"""Confere o controle de acesso da versão refatorada dos 3 projetos (só biblioteca padrão).

  python3 validation/check_access.py 1    # projeto 1, em 127.0.0.1:22201

Cada linha mostra o pedido, o status esperado e o recebido. Os níveis de acesso são os
da tabela "Proposed Behavior Changes" de cada relatório em reports/. Rode contra um
container recém-criado, como em check_endpoints.py.
"""
import base64
import json
import sys

from check_endpoints import ADMIN, PORTS, find_token, request, wait_until_up

FAILURES = []


def check(base, label, method, path, body, headers, expected):
    status, out = request(base, method, path, body, headers)
    ok = status in expected if isinstance(expected, tuple) else status == expected
    if not ok:
        FAILURES.append(label)
    shown = expected if not isinstance(expected, tuple) else "/".join(map(str, expected))
    print(f"{'ok  ' if ok else 'FALHA'} {status} (esperado {shown})  {label}  {str(out)[:90]}")
    return status, out


def login(base, path, body):
    status, out = request(base, "POST", path, body)
    token = find_token(out)
    if not token:
        sys.exit(f"login de {body.get('email')} falhou: {status} {out}")
    return {"Authorization": f"Bearer {token}"}


def tampered(headers):
    """Mesmo token com outro id no conteúdo: a assinatura deixa de bater."""
    token = headers["Authorization"].split(" ", 1)[1]
    payload, _, rest = token.partition(".")
    data = payload + "=" * (-len(payload) % 4)
    try:
        decoded = json.loads(base64.urlsafe_b64decode(data))
        for key in decoded:
            if key.endswith("id"):
                decoded[key] = 1
        payload = base64.urlsafe_b64encode(json.dumps(decoded).encode()).decode().rstrip("=")
    except ValueError:
        payload = payload[:-2] + ("AA" if not payload.endswith("AA") else "BB")
    return {"Authorization": f"Bearer {payload}.{rest}"}


def project_1(base):
    admin = login(base, "/login", {"email": "admin@loja.com", "senha": "admin123"})
    joao = login(base, "/login", {"email": "joao@email.com", "senha": "123456"})          # cliente, id 2
    novo = {"nome": "Cliente", "email": "cliente@x.com", "senha": "segredo1"}

    print("-- cadastro não cria administrador")
    check(base, "POST /usuarios tipo admin, sem token", "POST", "/usuarios", {**novo, "tipo": "admin"}, None, 403)
    check(base, "POST /usuarios tipo admin, token de cliente", "POST", "/usuarios", {**novo, "tipo": "admin"}, joao, 403)
    check(base, "POST /usuarios sem tipo, público", "POST", "/usuarios", novo, None, 201)
    check(base, "POST /usuarios tipo admin, token de admin", "POST", "/usuarios",
          {**novo, "email": "admin2@x.com", "tipo": "admin"}, admin, 201)

    protected = [
        ("POST", "/produtos", {"nome": "Teclado", "preco": 10, "estoque": 1, "categoria": "informatica"}),
        ("PUT", "/produtos/1", {"nome": "Teclado", "preco": 10, "estoque": 1, "categoria": "informatica"}),
        ("DELETE", "/produtos/1", None), ("GET", "/usuarios", None), ("GET", "/usuarios/1", None),
        ("POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 1}]}),
        ("GET", "/pedidos", None), ("GET", "/pedidos/usuario/2", None), ("PUT", "/pedidos/1/status", {"status": "enviado"}),
        ("GET", "/relatorios/vendas", None), ("POST", "/admin/reset-db", None), ("POST", "/admin/query", {"sql": "SELECT 1"}),
    ]
    print("-- rotas protegidas sem token: 401")
    for method, path, body in protected:
        check(base, f"{method} {path} sem token", method, path, body, None, 401)
    print("-- token adulterado: 401")
    check(base, "GET /usuarios com token adulterado", "GET", "/usuarios", None, tampered(admin), 401)
    check(base, "GET /usuarios com X-Admin-Token sem login", "GET", "/usuarios", None, ADMIN, 401)

    print("-- cliente fora do que é dele: 403")
    for method, path, body in protected:
        if path in ("/pedidos/usuario/2",) or (method == "POST" and path == "/pedidos"):
            continue
        check(base, f"{method} {path} como cliente", method, path, body, joao, 403)
    check(base, "GET /usuarios/1 (outro) como cliente", "GET", "/usuarios/1", None, joao, 403)
    check(base, "GET /pedidos/usuario/1 (outro) como cliente", "GET", "/pedidos/usuario/1", None, joao, 403)
    check(base, "POST /pedidos em nome de outro como cliente", "POST", "/pedidos",
          {"usuario_id": 1, "itens": [{"produto_id": 1, "quantidade": 1}]}, joao, 403)

    print("-- o que é do cliente e o que é público continua aberto")
    check(base, "GET /usuarios/2 (o próprio)", "GET", "/usuarios/2", None, joao, 200)
    check(base, "GET /pedidos/usuario/2 (os próprios)", "GET", "/pedidos/usuario/2", None, joao, 200)
    check(base, "POST /pedidos para si mesmo", "POST", "/pedidos",
          {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 1}]}, joao, 201)
    for path in ("/", "/health", "/produtos", "/produtos/1", "/produtos/busca?q=a"):
        check(base, f"GET {path} sem token", "GET", path, None, None, 200)
    check(base, "GET /relatorios/vendas como admin", "GET", "/relatorios/vendas", None, admin, 200)


def project_2(base):
    compra = {"usr": "Novo", "eml": "novo@x.com", "pwd": "senhaforte", "c_id": 1, "card": "4111222233334444"}
    print("-- e-mail novo continua público; o login passa a existir")
    check(base, "POST /api/checkout com e-mail novo, sem token", "POST", "/api/checkout", compra, None, 200)
    novo = login(base, "/api/login", {"email": "novo@x.com", "password": "senhaforte"})
    leonan = login(base, "/api/login", {"email": "leonan@fullcycle.com.br", "password": "123"})
    check(base, "POST /api/login com senha errada", "POST", "/api/login",
          {"email": "novo@x.com", "password": "errada"}, None, 401)

    print("-- compra na conta de outra pessoa")
    existente = {**compra, "eml": "leonan@fullcycle.com.br", "c_id": 2}
    check(base, "POST /api/checkout e-mail existente, sem token", "POST", "/api/checkout", existente, None, 401)
    check(base, "POST /api/checkout e-mail existente, token adulterado", "POST", "/api/checkout", existente, tampered(leonan), 401)
    check(base, "POST /api/checkout e-mail existente, token de outro", "POST", "/api/checkout", existente, novo, 403)
    check(base, "POST /api/checkout e-mail existente, token do dono", "POST", "/api/checkout", existente, leonan, 200)

    print("-- relatório financeiro e exclusão")
    check(base, "GET /api/admin/financial-report sem token", "GET", "/api/admin/financial-report", None, None, 403)
    check(base, "GET /api/admin/financial-report com Bearer de usuário", "GET", "/api/admin/financial-report", None, leonan, 403)
    check(base, "GET /api/admin/financial-report com X-Admin-Token", "GET", "/api/admin/financial-report", None, ADMIN, 200)
    check(base, "DELETE /api/users/1 sem token", "DELETE", "/api/users/1", None, None, 401)
    check(base, "DELETE /api/users/1 com token de outro", "DELETE", "/api/users/1", None, novo, 403)
    check(base, "DELETE /api/users/1 com token do dono", "DELETE", "/api/users/1", None, leonan, 200)


def project_3(base):
    admin = login(base, "/login", {"email": "joao@email.com", "password": "1234"})     # admin, id 1
    maria = login(base, "/login", {"email": "maria@email.com", "password": "abcd"})    # user, id 2
    novo = {"name": "Eva", "email": "eva@x.com", "password": "abcd1"}

    print("-- cadastro e alteração não criam administrador")
    check(base, "POST /users role admin, sem token", "POST", "/users", {**novo, "role": "admin"}, None, 403)
    check(base, "POST /users role manager, sem token", "POST", "/users", {**novo, "role": "manager"}, None, 403)
    check(base, "POST /users role admin, token de user", "POST", "/users", {**novo, "role": "admin"}, maria, 403)
    check(base, "PUT /users/2 role admin (a própria conta), token de user", "PUT", "/users/2", {"role": "admin"}, maria, 403)
    check(base, "PUT /users/3 (outra conta), token de user", "PUT", "/users/3", {"name": "x"}, maria, 403)
    check(base, "POST /users sem role, público", "POST", "/users", novo, None, 201)
    check(base, "POST /users role admin, token de admin", "POST", "/users",
          {**novo, "email": "eva2@x.com", "role": "admin"}, admin, 201)

    protected = [
        ("GET", "/users", None), ("GET", "/users/1", None), ("PUT", "/users/1", {"name": "x"}), ("DELETE", "/users/1", None),
        ("GET", "/users/1/tasks", None), ("GET", "/tasks", None), ("GET", "/tasks/1", None), ("GET", "/tasks/stats", None),
        ("GET", "/tasks/search?q=a", None), ("POST", "/tasks", {"title": "Nova tarefa"}), ("PUT", "/tasks/1", {"title": "abc"}),
        ("DELETE", "/tasks/1", None), ("GET", "/reports/summary", None), ("GET", "/reports/user/1", None),
        ("POST", "/categories", {"name": "Nova"}), ("PUT", "/categories/1", {"name": "x"}), ("DELETE", "/categories/1", None),
    ]
    print("-- rotas protegidas sem token: 401")
    for method, path, body in protected:
        check(base, f"{method} {path} sem token", method, path, body, None, 401)
    check(base, "GET /users com token adulterado", "GET", "/users", None, tampered(admin), 401)

    print("-- user comum fora do que é dele: 403")
    for method, path, body in [("GET", "/users", None), ("GET", "/users/1", None), ("DELETE", "/users/1", None),
                               ("GET", "/reports/summary", None), ("GET", "/reports/user/1", None),
                               ("PUT", "/tasks/1", {"title": "abc"}), ("DELETE", "/tasks/1", None),
                               ("POST", "/categories", {"name": "Nova"}), ("PUT", "/categories/1", {"name": "x"}),
                               ("DELETE", "/categories/1", None)]:
        check(base, f"{method} {path} como user", method, path, body, maria, 403)

    print("-- o que é do user e o que é público continua aberto")
    for path in ("/users/2", "/users/2/tasks", "/reports/user/2", "/tasks", "/tasks/stats"):
        check(base, f"GET {path} como user", "GET", path, None, maria, 200)
    check(base, "POST /tasks como user", "POST", "/tasks", {"title": "Minha tarefa", "user_id": 2}, maria, 201)
    for path in ("/", "/health", "/categories"):
        check(base, f"GET {path} sem token", "GET", path, None, None, 200)
    check(base, "GET /reports/summary como admin", "GET", "/reports/summary", None, admin, 200)


def main():
    project = sys.argv[1]
    base = f"http://127.0.0.1:{PORTS[project]}"
    wait_until_up(base, project)
    {"1": project_1, "2": project_2, "3": project_3}[project](base)
    print(f"projeto {project}: {'todas as checagens passaram' if not FAILURES else f'{len(FAILURES)} falha(s)'}")
    sys.exit(1 if FAILURES else 0)


if __name__ == "__main__":
    main()
