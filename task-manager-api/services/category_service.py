from database import commit, db
from errors import NotFoundError
from models.category import Category
from validators import category_validator


def _get_or_404(category_id):
    category = Category.find(category_id)
    if category is None:
        raise NotFoundError('Categoria não encontrada')
    return category


def list_categories():
    return [{**category.to_dict(), 'task_count': task_count}
            for category, task_count in Category.all_with_task_count()]


def create_category(data):
    category = Category(**category_validator.validate_create(data))
    db.session.add(category)
    commit('Erro ao criar categoria')
    return category


def update_category(category_id, data):
    category = _get_or_404(category_id)
    for field, value in category_validator.validate_update(data).items():
        setattr(category, field, value)
    commit('Erro ao atualizar')
    return category


def delete_category(category_id):
    """O relacionamento do ORM grava NULL em category_id das tarefas da categoria."""
    db.session.delete(_get_or_404(category_id))
    commit('Erro ao deletar')
