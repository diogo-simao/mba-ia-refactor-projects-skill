def completion_rate(done, total):
    """Percentual concluído com 2 casas; 0 quando não há itens."""
    if total == 0:
        return 0
    return round((done / total) * 100, 2)
