from .. import db #, login_manager # login_manager is used in models/__init__.py for load_user
from flask_login import UserMixin
from sqlalchemy import Column, Integer, String, ForeignKey, Date, DateTime, Text, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
# Import related models for relationships, using string notation if they are in other files and imported in models/__init__.py
# from .organizational import School # Example: if School was needed for a direct type hint not using string.

class Person(db.Model):
    __tablename__ = 'persons'
    id = Column(Integer, primary_key=True, autoincrement=True)
    last_name = Column(String(100), nullable=False)
    first_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=True)
    gender = Column(String(10), CheckConstraint("gender IN ('Male', 'Female', 'Other')"))
    birthday = Column(Date)
    nationality = Column(String(100), default='Haitian')
    photo_url = Column(Text)
    sne = Column(String(100), unique=True)
    nif_cin = Column(String(100), unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    def __repr__(self): return f'<Person {self.first_name} {self.last_name}>'

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, autoincrement=True)
    person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), unique=True)
    username = Column(String(100), nullable=False, unique=True)
    password_hash = Column(String(128), nullable=False)
    is_active_user = Column(Integer, default=1) # Consider Boolean for direct use if DB supports it well.

    person = relationship('Person', backref=db.backref('user_account', uselist=False, cascade="all, delete-orphan"))

    @property
    def is_authenticated(self): return True
    @property
    def is_active(self): return self.is_active_user == 1
    @property
    def is_anonymous(self): return False
    def get_id(self): return str(self.id)
    def __repr__(self): return f'<User {self.username}>'

    def has_role(self, role_name, school_id=None):
        """
        Checks if the user has a specific role.
        - role_name: The name of the role to check.
        - school_id:
            - If an integer, checks for the role in that specific school.
            - If '__SYSTEM__', checks for a system-level role (school_id is NULL).
            - If None (default), checks for any role with that name, regardless of school.
              This might need refinement if a role name can exist at both system and school level
              and distinction is needed without explicit school_id.
        """
        query = self.user_roles_association.join(Role).filter(Role.name == role_name)
        if school_id == "__SYSTEM__":
            query = query.filter(Role.school_id.is_(None))
        elif school_id is not None:
            query = query.filter(Role.school_id == school_id)
        # If school_id is None, no additional filtering on school_id, finds any role with that name.
        return query.count() > 0

    def has_permission(self, permission_name):
        """Checks if the user has a specific permission through any of their roles."""
        return db.session.query(Permission.id).join(RolePermission, RolePermission.permission_id == Permission.id)\
            .join(Role, Role.id == RolePermission.role_id)\
            .join(UserRole, UserRole.role_id == Role.id)\
            .filter(UserRole.user_id == self.id)\
            .filter(Permission.name == permission_name)\
            .count() > 0

# load_user function is moved to pakmo/models/__init__.py as it needs User and login_manager

class Role(db.Model):
    __tablename__ = 'roles'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)

    school = relationship('School', backref=db.backref('roles', lazy='dynamic'))
    __table_args__ = (UniqueConstraint('school_id', 'name', name='uq_school_role_name'),)
    def __repr__(self): return f'<Role {self.name} (School ID: {self.school_id})>'

class UserRole(db.Model):
    __tablename__ = 'user_roles'
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    role_id = Column(Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True)

    user = relationship('User', backref=db.backref('user_roles_association', lazy='dynamic', cascade="all, delete-orphan"))
    role = relationship('Role', backref=db.backref('user_roles_association', lazy='dynamic', cascade="all, delete-orphan"))
    def __repr__(self): return f'<UserRole UserID: {self.user_id} RoleID: {self.role_id}>'

class Permission(db.Model):
    __tablename__ = 'permissions'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    def __repr__(self): return f'<Permission {self.name}>'

class RolePermission(db.Model):
    __tablename__ = 'role_permissions'
    role_id = Column(Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True)
    permission_id = Column(Integer, ForeignKey('permissions.id', ondelete='CASCADE'), primary_key=True)

    role = relationship('Role', backref=db.backref('role_permissions_association', lazy='dynamic', cascade="all, delete-orphan"))
    permission = relationship('Permission', backref=db.backref('role_permissions_association', lazy='dynamic', cascade="all, delete-orphan"))
    def __repr__(self): return f'<RolePermission RoleID: {self.role_id} PermissionID: {self.permission_id}>'

class SchoolMembership(db.Model):
    __tablename__ = 'school_memberships'
    person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), primary_key=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), primary_key=True)
    role = Column(String(50), CheckConstraint("role IN ('student', 'teacher', 'guardian', 'staff', 'admin')"), primary_key=True)
    school_specific_id = Column(String(100))
    status = Column(String(50), CheckConstraint("status IN ('active', 'inactive', 'alumni', 'archived')"), default='active')
    start_date = Column(Date)
    end_date = Column(Date)

    person = relationship('Person', backref=db.backref('school_memberships_association', lazy='dynamic', cascade="all, delete-orphan"))
    school = relationship('School', backref=db.backref('school_memberships_association', lazy='dynamic', cascade="all, delete-orphan"))
    def __repr__(self): return f'<SchoolMembership PersonID: {self.person_id} SchoolID: {self.school_id} Role: {self.role}>'

class StudentGuardianRelationship(db.Model):
    __tablename__ = 'student_guardian_relationships'
    student_person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), primary_key=True)
    guardian_person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), primary_key=True)
    relationship_type = Column(String(100), nullable=False)
    is_primary_contact = Column(Integer, default=0) # Consider Boolean

    student = relationship('Person', foreign_keys=[student_person_id], backref=db.backref('guardian_associations', lazy='dynamic', cascade="all, delete-orphan"))
    guardian = relationship('Person', foreign_keys=[guardian_person_id], backref=db.backref('student_associations', lazy='dynamic', cascade="all, delete-orphan"))
    def __repr__(self): return f'<StudentGuardianRelationship StudentID: {self.student_person_id} GuardianID: {self.guardian_person_id}>'
