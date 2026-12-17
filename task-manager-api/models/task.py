from sqlalchemy.orm import joinedload

from database import PersistenceMixin, db
from utils.time import utcnow

TASK_STATUSES = ('pending', 'in_progress', 'done', 'cancelled')
DONE_STATUS = 'done'
CLOSED_STATUSES = (DONE_STATUS, 'cancelled')
DEFAULT_STATUS = 'pending'

MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}

TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 200
TAG_SEPARATOR = ','


class Task(PersistenceMixin, db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    # ---- regras da entidade

    def is_overdue(self, now=None):
        if not self.due_date or self.status in CLOSED_STATUSES:
            return False
        return self.due_date < (now or utcnow())

    def is_high_priority(self):
        return self.priority <= HIGH_PRIORITY_MAX

    def tag_list(self):
        return self.tags.split(TAG_SEPARATOR) if self.tags else []

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tag_list(),
        }

    # ---- consultas

    @classmethod
    def find(cls, task_id):
        return db.session.get(cls, task_id)

    @classmethod
    def list_all(cls, with_relations=False):
        query = db.select(cls).order_by(cls.id)
        if with_relations:
            query = query.options(joinedload(cls.user), joinedload(cls.category))
        return db.session.scalars(query).all()

    @classmethod
    def list_by_user(cls, user_id):
        return db.session.scalars(db.select(cls).where(cls.user_id == user_id).order_by(cls.id)).all()

    @classmethod
    def list_with_due_date(cls):
        return db.session.scalars(db.select(cls).where(cls.due_date.is_not(None)).order_by(cls.id)).all()

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        query = db.select(cls)
        if text:
            pattern = f'%{text}%'
            query = query.where(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            query = query.where(cls.status == status)
        if priority is not None:
            query = query.where(cls.priority == priority)
        if user_id is not None:
            query = query.where(cls.user_id == user_id)
        return db.session.scalars(query.order_by(cls.id)).all()

    @classmethod
    def count(cls, *conditions):
        return db.session.scalar(db.select(db.func.count(cls.id)).where(*conditions))

    @classmethod
    def count_grouped_by(cls, column):
        rows = db.session.execute(db.select(column, db.func.count(cls.id)).group_by(column)).all()
        return {key: total for key, total in rows}

    @classmethod
    def count_by_status(cls):
        return cls.count_grouped_by(cls.status)

    @classmethod
    def count_by_priority(cls):
        return cls.count_grouped_by(cls.priority)

    @classmethod
    def count_by_category(cls):
        return cls.count_grouped_by(cls.category_id)

    @classmethod
    def count_by_user(cls):
        return cls.count_grouped_by(cls.user_id)

    @classmethod
    def count_done_by_user(cls):
        rows = db.session.execute(
            db.select(cls.user_id, db.func.count(cls.id)).where(cls.status == DONE_STATUS).group_by(cls.user_id)
        ).all()
        return {key: total for key, total in rows}

    @classmethod
    def delete_by_user(cls, user_id):
        for task in cls.list_by_user(user_id):
            db.session.delete(task)
