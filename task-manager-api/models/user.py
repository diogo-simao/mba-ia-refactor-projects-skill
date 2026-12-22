import hashlib
from hmac import compare_digest

from sqlalchemy import func, select
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from utils.dates import utc_now

ADMIN_ROLE = 'admin'
DEFAULT_ROLE = 'user'
VALID_ROLES = ('user', 'admin', 'manager')
PASSWORD_MIN_LENGTH = 4
MODERN_HASH_PREFIXES = ('scrypt:', 'pbkdf2:')


def _legacy_md5(password):
    return hashlib.md5(password.encode()).hexdigest()


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        if self.has_legacy_password():
            return compare_digest(self.password.encode(), _legacy_md5(password).encode())
        return check_password_hash(self.password, password)

    def has_legacy_password(self):
        return not self.password.startswith(MODERN_HASH_PREFIXES)

    def is_admin(self):
        return self.role == ADMIN_ROLE

    @classmethod
    def find(cls, user_id):
        return db.session.get(cls, user_id)

    @classmethod
    def count(cls):
        return db.session.scalar(select(func.count(cls.id)))

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalars(select(cls).where(cls.email == email)).first()

    @classmethod
    def all_with_task_count(cls):
        from models.task import Task
        stmt = (
            select(cls, func.count(Task.id))
            .outerjoin(Task, Task.user_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        )
        return db.session.execute(stmt).all()
