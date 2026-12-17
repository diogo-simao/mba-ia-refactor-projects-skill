import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

from database import PersistenceMixin, db
from utils.time import utcnow

USER_ROLES = ('user', 'admin', 'manager')
DEFAULT_ROLE = 'user'
MIN_PASSWORD_LENGTH = 4
EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
LEGACY_HASH_PATTERN = re.compile(r'^[0-9a-f]{32}$')


def is_valid_email(email):
    return isinstance(email, str) and EMAIL_PATTERN.match(email) is not None


class User(PersistenceMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        """Dados públicos do usuário. A senha (hash) nunca sai na resposta."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    # ---- senha

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def has_legacy_password(self):
        return bool(self.password) and LEGACY_HASH_PATTERN.match(self.password) is not None

    def check_password(self, password):
        """Confere a senha. Aceita o MD5 antigo, que deve ser regravado pelo chamador."""
        if self.has_legacy_password():
            legacy = hashlib.md5(password.encode()).hexdigest()
            return hmac.compare_digest(self.password, legacy)
        return check_password_hash(self.password, password)

    # ---- consultas

    @classmethod
    def find(cls, user_id):
        return db.session.get(cls, user_id)

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalars(db.select(cls).where(cls.email == email)).first()

    @classmethod
    def list_all(cls):
        return db.session.scalars(db.select(cls).order_by(cls.id)).all()

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(db.func.count(cls.id)))
