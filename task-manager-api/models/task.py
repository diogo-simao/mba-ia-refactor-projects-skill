from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import joinedload

from database import db
from utils.dates import utc_now

STATUS_PENDING = 'pending'
STATUS_IN_PROGRESS = 'in_progress'
STATUS_DONE = 'done'
STATUS_CANCELLED = 'cancelled'
VALID_STATUSES = (STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_DONE, STATUS_CANCELLED)
CLOSED_STATUSES = (STATUS_DONE, STATUS_CANCELLED)

DEFAULT_STATUS = STATUS_PENDING
DEFAULT_PRIORITY = 3
PRIORITY_MIN = 1
PRIORITY_MAX = 5
HIGH_PRIORITY_MAX = 2
TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 200
TAG_SEPARATOR = ','


def completion_rate(done, total):
    """Percentual concluído com duas casas; 0 quando não há tarefas."""
    return round((done / total) * 100, 2) if total > 0 else 0


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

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
            'tags': self.tags.split(TAG_SEPARATOR) if self.tags else [],
        }

    def to_summary_dict(self):
        """Formato resumido usado na listagem de tarefas de um usuário."""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'overdue': self.is_overdue(),
        }

    def is_overdue(self, now=None):
        if not self.due_date or self.status in CLOSED_STATUSES:
            return False
        return self.due_date < (now or utc_now())

    @staticmethod
    def join_tags(tags):
        return TAG_SEPARATOR.join(tags)

    @classmethod
    def find(cls, task_id):
        return db.session.get(cls, task_id)

    @classmethod
    def all_with_relations(cls):
        stmt = select(cls).options(joinedload(cls.user), joinedload(cls.category)).order_by(cls.id)
        return db.session.scalars(stmt).unique().all()

    @classmethod
    def for_user(cls, user_id):
        return db.session.scalars(select(cls).where(cls.user_id == user_id).order_by(cls.id)).all()

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        stmt = select(cls)
        if text:
            pattern = f'%{text}%'
            stmt = stmt.where(or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            stmt = stmt.where(cls.status == status)
        if priority is not None:
            stmt = stmt.where(cls.priority == priority)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return db.session.scalars(stmt.order_by(cls.id)).all()

    @classmethod
    def count(cls, *conditions):
        return db.session.scalar(select(func.count(cls.id)).where(*conditions))

    @classmethod
    def count_by(cls, column, *conditions):
        stmt = select(column, func.count(cls.id)).where(*conditions).group_by(column)
        return dict(db.session.execute(stmt).all())

    @classmethod
    def open_with_due_date(cls, *conditions):
        stmt = (
            select(cls)
            .where(cls.due_date.isnot(None), cls.status.notin_(CLOSED_STATUSES), *conditions)
            .order_by(cls.id)
        )
        return db.session.scalars(stmt).all()

    @classmethod
    def completion_by_user(cls):
        from models.user import User
        done = func.coalesce(func.sum(case((cls.status == STATUS_DONE, 1), else_=0)), 0)
        stmt = (
            select(User.id, User.name, func.count(cls.id), done)
            .outerjoin(cls, cls.user_id == User.id)
            .group_by(User.id)
            .order_by(User.id)
        )
        return db.session.execute(stmt).all()
