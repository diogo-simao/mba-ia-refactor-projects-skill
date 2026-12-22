class ErroAplicacao(Exception):
    """Erro previsto. O tratador central devolve {"erro": mensagem} com o status da classe."""

    status_code = 500

    def __init__(self, mensagem, sucesso=None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.sucesso = sucesso

    def to_dict(self):
        corpo = {"erro": self.mensagem}
        if self.sucesso is not None:
            corpo["sucesso"] = self.sucesso
        return corpo


class ErroValidacao(ErroAplicacao):
    status_code = 400


class NaoAutenticado(ErroAplicacao):
    status_code = 401


class AcessoNegado(ErroAplicacao):
    status_code = 403


class NaoEncontrado(ErroAplicacao):
    status_code = 404
