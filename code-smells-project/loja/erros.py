"""Exceções de domínio. O tratador central (middlewares/tratador_erros.py) traduz para HTTP."""


class ErroApi(Exception):
    status_code = 400

    def __init__(self, mensagem, sucesso=None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.sucesso = sucesso

    def para_dict(self):
        corpo = {"erro": self.mensagem}
        if self.sucesso is not None:
            corpo["sucesso"] = self.sucesso
        return corpo


class ErroValidacao(ErroApi):
    status_code = 400


class NaoAutenticado(ErroApi):
    status_code = 401


class AcessoNegado(ErroApi):
    status_code = 403


class NaoEncontrado(ErroApi):
    status_code = 404
