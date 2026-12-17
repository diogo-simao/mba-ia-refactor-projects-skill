"""Leitura do corpo JSON com a mesma resposta de erro de antes.

Com o debug desligado, o Flask troca a mensagem "Failed to decode JSON object: ..." por uma
genérica. A API sempre devolveu a mensagem detalhada no 400 de JSON malformado, então ela é mantida.
"""
from flask import Request
from werkzeug.wrappers import Request as WerkzeugRequest


class ApiRequest(Request):
    def on_json_loading_failed(self, e):
        return WerkzeugRequest.on_json_loading_failed(self, e)
