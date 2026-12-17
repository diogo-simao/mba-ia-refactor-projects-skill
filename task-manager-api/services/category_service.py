"""CRUD de categorias."""
from errors import NotFoundError
from models.category import Category
from models.task import Task
from validators.category_validator import validate_category_changes, validate_new_category

CATEGORY_NOT_FOUND = 'Categoria não encontrada'


def get_category(category_id):
    category = Category.find(category_id)
    if category is None:
        raise NotFoundError(CATEGORY_NOT_FOUND)
    return category


def list_categories_with_task_count():
    counts = Task.count_by_category()
    return [(category, counts.get(category.id, 0)) for category in Category.list_all()]


def create_category(data):
    category = Category(**validate_new_category(data))
    return category.save('Erro ao criar categoria')


def update_category(category, data):
    for name, value in validate_category_changes(data).items():
        setattr(category, name, value)
    return category.save('Erro ao atualizar')


def delete_category(category_id):
    # As tasks da categoria ficam com category_id nulo (relationship padrão do SQLAlchemy).
    get_category(category_id).remove('Erro ao deletar')
