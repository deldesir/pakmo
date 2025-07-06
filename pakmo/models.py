from . import db, login_manager
from flask_login import UserMixin
from sqlalchemy import Column, Integer, String, ForeignKey, Date, DateTime, Text, UniqueConstraint, CheckConstraint, Time, Float
# ^ Added Time and Float manually to the known good base from turn 3
from sqlalchemy.orm import relationship
from datetime import datetime

# Original models from Turn 3 output started here...
# (School, Department, City, SchoolSetting)
class School(db.Model):
    __tablename__ = 'schools'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    motto = Column(Text)
    logo_url = Column(Text)
    address = Column(Text)
    phone = Column(String(50))
    email = Column(String(255), unique=True)
    website = Column(Text)
    principal_name = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    def __repr__(self): return f'<School {self.name}>'

class Department(db.Model):
    __tablename__ = 'departments'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    def __repr__(self): return f'<Department {self.name}>'

class City(db.Model):
    __tablename__ = 'cities'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    department_id = Column(Integer, ForeignKey('departments.id'), nullable=False)
    department = relationship('Department', backref=db.backref('cities', lazy='dynamic'))
    def __repr__(self): return f'<City {self.name}>'

class SchoolSetting(db.Model):
    __tablename__ = 'school_settings'
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), primary_key=True)
    setting_key = Column(String(100), primary_key=True)
    setting_value = Column(Text, nullable=False)
    school = relationship('School', backref=db.backref('settings', lazy='dynamic', cascade="all, delete-orphan"))
    def __repr__(self): return f'<SchoolSetting {self.school_id} - {self.setting_key}>'

# (Person, User, Role, UserRole, Permission, RolePermission, SchoolMembership, StudentGuardianRelationship, OrganizationalUnit)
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
    is_active_user = Column(Integer, default=1)
    person = relationship('Person', backref=db.backref('user_account', uselist=False, cascade="all, delete-orphan"))
    @property
    def is_authenticated(self): return True
    @property
    def is_active(self): return self.is_active_user == 1
    @property
    def is_anonymous(self): return False
    def get_id(self): return str(self.id)
    def __repr__(self): return f'<User {self.username}>'

    def has_role(self, role_name, school_id=None): # Added school_id parameter for flexibility
        """
        Checks if the user has a specific role.
        If school_id is provided, it checks for a role specific to that school.
        If school_id is None (default), it can check for system-wide roles (where role.school_id is None)
        or any role with that name if the check for role.school_id is also None.
        For a general 'SystemAdmin' check, one might specifically pass school_id='__system__' or handle it.
        A simpler check for any role with that name:
        return self.user_roles_association.join(Role).filter(Role.name == role_name).count() > 0
        """
        query = self.user_roles_association.join(Role).filter(Role.name == role_name)

        # Handling for school_id:
        # 1. If school_id is explicitly passed as None, we check for system roles (role.school_id IS NULL)
        # 2. If school_id is an integer, we check for roles of that specific school.
        # 3. If school_id is not passed (remains default None in this signature),
        #    the original intention might be ambiguous. Let's assume for now that
        #    if school_id is None, we are looking for a system role (role.school_id IS NULL).
        #    If the user can have a role name at multiple schools or system level, this needs care.

        # Let's refine: if school_id is provided (even if it's None for system roles), filter by it.
        # If school_id parameter is not provided by the caller, then don't filter by school_id (any school or system).
        # For this, we need a sentinel value or a different way to interpret the default None.
        # A common pattern: school_id=False means any school/system, school_id=None means system, school_id=1 means school 1.

        # Simpler approach for now: This method will check for a role name.
        # If you need to distinguish system vs school role of the same name, the caller or this method needs more info.
        # The `ensure_system_admin_role_and_permissions` creates 'SystemAdmin' with school_id=None.
        # So, to check for 'SystemAdmin', we'd expect Role.school_id to be None.

        if school_id is not None: # If a specific school_id (or None for system explicitly) is given
            query = query.filter(Role.school_id == school_id)
        # If school_id is the default None (i.e., not passed by caller), this means "any school or system".
        # However, if we want to specifically check for a SYSTEM role (e.g. "SystemAdmin"),
        # we should ensure role.school_id IS NULL.
        # Let's make the default check for a system role if school_id is None.
        # And if a school_id is given, it checks for that school.
        # For "any role with that name", we'd omit the school_id filter.

        # Revised logic:
        # - If role_name is 'SystemAdmin', assume we're checking the system role (school_id is None).
        # - For other roles, if school_id is passed, use it.
        # - If school_id is not passed for non-SystemAdmin roles, it's ambiguous.
        # For now, this implementation will find a role by name.
        # The `ensure_system_admin_role_and_permissions` creates 'SystemAdmin' with school_id=None.

        # Let's stick to a clear interpretation:
        # school_id=None (default) -> checks for a system role (role.school_id IS NULL)
        # school_id=<integer> -> checks for a role in that specific school
        # To check for a role name irrespective of school, a different method or flag would be needed.

        # Final refined logic for this iteration:
        # The method will check if the user has a role with role_name.
        # If school_id is provided as an argument (can be an int for a school, or None for a system role),
        # it will also filter by that school_id.
        # If school_id is NOT provided as an argument (i.e. default of the parameter),
        # then it will NOT filter by school_id, meaning it finds any role with that name.
        # This is not what I wrote above. Let's simplify.

        # Simplest version: checks if user has a role by this name, period.
        # return self.user_roles_association.join(Role).filter(Role.name == role_name).count() > 0

        # Version that allows specifying system role (school_id=None) or specific school role
        # The `school_id=None` in method signature is for the *parameter itself*.
        if school_id == "__SYSTEM__": # Special marker for system roles
            return self.user_roles_association.join(Role).filter(
                Role.name == role_name,
                Role.school_id.is_(None)
            ).count() > 0
        elif school_id is not None: # Integer school_id
            return self.user_roles_association.join(Role).filter(
                Role.name == role_name,
                Role.school_id == school_id
            ).count() > 0
        else: # school_id parameter was not provided, check for any role with this name
            return self.user_roles_association.join(Role).filter(Role.name == role_name).count() > 0

    def has_permission(self, permission_name):
        """Checks if the user has a specific permission through any of their roles."""
        # This query joins User -> UserRole -> Role -> RolePermission -> Permission
        # It effectively asks: "Does this user have any role that, in turn, has this permission?"
        return db.session.query(Permission.id).join(RolePermission, RolePermission.permission_id == Permission.id)\
            .join(Role, Role.id == RolePermission.role_id)\
            .join(UserRole, UserRole.role_id == Role.id)\
            .filter(UserRole.user_id == self.id)\
            .filter(Permission.name == permission_name)\
            .count() > 0


@login_manager.user_loader
def load_user(user_id): return User.query.get(int(user_id))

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
    is_primary_contact = Column(Integer, default=0)
    student = relationship('Person', foreign_keys=[student_person_id], backref=db.backref('guardian_associations', lazy='dynamic', cascade="all, delete-orphan"))
    guardian = relationship('Person', foreign_keys=[guardian_person_id], backref=db.backref('student_associations', lazy='dynamic', cascade="all, delete-orphan"))
    def __repr__(self): return f'<StudentGuardianRelationship StudentID: {self.student_person_id} GuardianID: {self.guardian_person_id}>'

class OrganizationalUnit(db.Model):
    __tablename__ = 'organizational_units'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    school_id = Column(Integer, ForeignKey('schools.id'), nullable=True)
    school = relationship('School', backref=db.backref('organizational_units', lazy='dynamic'))
    def __repr__(self): return f'<OrganizationalUnit {self.name}>'

# (AcademicPeriod, EducationLevel, Subject, Course - from Phase 2)
class AcademicPeriod(db.Model):
    __tablename__ = 'academic_periods'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    name = Column(String(100), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    parent_id = Column(Integer, ForeignKey('academic_periods.id', ondelete='CASCADE'), nullable=True)
    school = relationship('School', backref=db.backref('academic_periods', lazy='dynamic', cascade="all, delete-orphan"))
    children_periods = relationship('AcademicPeriod', backref=db.backref('parent_period', remote_side=[id]), lazy='dynamic', cascade="all, delete-orphan")
    def __repr__(self): return f'<AcademicPeriod {self.name} (School ID: {self.school_id})>'

class EducationLevel(db.Model):
    __tablename__ = 'education_levels'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    parent_id = Column(Integer, ForeignKey('education_levels.id', ondelete='CASCADE'), nullable=True)
    name = Column(String(100), nullable=False)
    level_type_name = Column(String(100))
    is_enrollable = Column(Integer, default=0)
    school = relationship('School', backref=db.backref('education_levels', lazy='dynamic', cascade="all, delete-orphan"))
    children_levels = relationship('EducationLevel', backref=db.backref('parent_level', remote_side=[id]), lazy='dynamic', cascade="all, delete-orphan")
    def __repr__(self): return f'<EducationLevel {self.name} (School ID: {self.school_id})>'

class Subject(db.Model):
    __tablename__ = 'subjects'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    name = Column(String(150), nullable=False)
    code = Column(String(50))
    school = relationship('School', backref=db.backref('subjects', lazy='dynamic', cascade="all, delete-orphan"))
    __table_args__ = (UniqueConstraint('school_id', 'name', name='uq_school_subject_name'),)
    def __repr__(self): return f'<Subject {self.name} (School ID: {self.school_id})>'

class Course(db.Model):
    __tablename__ = 'courses_new'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    academic_period_id = Column(Integer, ForeignKey('academic_periods.id'), nullable=False)
    subject_id = Column(Integer, ForeignKey('subjects.id'), nullable=False)
    education_level_id = Column(Integer, ForeignKey('education_levels.id'), nullable=True)
    teacher_person_id = Column(Integer, ForeignKey('persons.id'), nullable=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    school = relationship('School', backref=db.backref('courses_new', lazy='dynamic', cascade="all, delete-orphan"))
    academic_period = relationship('AcademicPeriod', backref=db.backref('courses', lazy='dynamic'))
    subject = relationship('Subject', backref=db.backref('courses', lazy='dynamic'))
    education_level = relationship('EducationLevel', backref=db.backref('courses', lazy='dynamic'))
    teacher = relationship('Person', foreign_keys=[teacher_person_id], backref=db.backref('courses_taught', lazy='dynamic'))
    def __repr__(self): return f'<Course {self.name} (ID: {self.id})>'

# (ContactLog, MessageTemplate, SiteSetting - from old schema, adapted)
class ContactLog(db.Model):
    __tablename__ = 'contact_log'
    id = db.Column(db.Integer, primary_key=True) # Using db.Column for consistency with original paste
    student_person_id = db.Column(db.Integer, db.ForeignKey('persons.id'), nullable=False)
    contacted_by_person_id = db.Column(db.Integer, db.ForeignKey('persons.id'), nullable=False)
    contact_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    method = db.Column(db.String(50), nullable=True)
    reason = db.Column(db.String(255), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    student_person = db.relationship('Person', foreign_keys=[student_person_id], backref=db.backref('contact_logs_received', lazy='dynamic', cascade="all, delete-orphan"))
    contacted_by_person = db.relationship('Person', foreign_keys=[contacted_by_person_id], backref=db.backref('contact_logs_made', lazy='dynamic'))
    def __repr__(self): return f'<ContactLog {self.id} for student {self.student_person_id}>'

class MessageTemplate(db.Model):
    __tablename__ = 'message_template'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    template_text = Column(db.Text, nullable=False)
    description = Column(db.Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    def __repr__(self): return f'<MessageTemplate {self.name}>'

class SiteSetting(db.Model):
    __tablename__ = 'site_setting'
    id = Column(Integer, primary_key=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(db.Text, nullable=True)
    description = Column(db.Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    def __repr__(self): return f'<SiteSetting {self.key}>'

# --- Phase 7: CourseSection Model ---
class CourseSection(db.Model):
    __tablename__ = 'course_sections'
    id = Column(Integer, primary_key=True, autoincrement=True)
    course_id = Column(Integer, ForeignKey('courses_new.id', ondelete='CASCADE'), nullable=False)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    academic_period_id = Column(Integer, ForeignKey('academic_periods.id', ondelete='CASCADE'), nullable=False)
    section_identifier = Column(String(50), nullable=False)
    teacher_person_id = Column(Integer, ForeignKey('persons.id'), nullable=True)
    max_capacity = Column(Integer, nullable=True)
    meeting_days = Column(String(100), nullable=True)
    start_time = Column(Time, nullable=True)
    end_time = Column(Time, nullable=True)
    location = Column(String(100), nullable=True)
    status = Column(String(50), default='active', nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    course = relationship('Course', backref=db.backref('sections', lazy='dynamic', cascade="all, delete-orphan"))
    school = relationship('School', backref=db.backref('course_sections', lazy='dynamic'))
    academic_period = relationship('AcademicPeriod', backref=db.backref('course_sections', lazy='dynamic'))
    teacher = relationship('Person', foreign_keys=[teacher_person_id], backref=db.backref('sections_taught', lazy='dynamic'))
    __table_args__ = (
        UniqueConstraint('course_id', 'academic_period_id', 'section_identifier', name='uq_course_period_section_identifier'),
        CheckConstraint(status.in_(['active', 'pending_approval', 'full', 'cancelled', 'completed']), name='ck_section_status'),
    )
    def __repr__(self): return f'<CourseSection ID:{self.id} {self.section_identifier}>'

# --- Phase 3 & 6: CourseEnrollment Model (Updated for Sections) ---
class CourseEnrollment(db.Model):
    __tablename__ = 'course_enrollments'
    id = Column(Integer, primary_key=True, autoincrement=True)
    student_person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), nullable=False)
    course_id = Column(Integer, ForeignKey('courses_new.id', ondelete='CASCADE'), nullable=False)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    enrollment_date = Column(Date, nullable=False, default=datetime.utcnow)
    status = Column(String(50), nullable=False, default='enrolled')
    final_grade = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    course_section_id = Column(Integer, ForeignKey('course_sections.id', name='fk_course_enrollments_course_section_id_course_sections'), nullable=True)

    student_person = relationship('Person', backref=db.backref('course_enrollments', lazy='dynamic', cascade="all, delete-orphan"))
    course = relationship('Course', backref=db.backref('enrollments_to_course', lazy='dynamic'))
    school = relationship('School', backref=db.backref('course_enrollments', lazy='dynamic', cascade="all, delete-orphan"))
    course_section = relationship('CourseSection', backref=db.backref('enrollments', lazy='dynamic', cascade="all, delete-orphan"))

    __table_args__ = (
        UniqueConstraint('student_person_id', 'course_section_id', name='uq_student_section_enrollment'), # Main UQ if section is used
        CheckConstraint(status.in_(['enrolled', 'withdrawn', 'completed', 'auditing', 'incomplete', 'failed', 'dropped']), name='ck_enrollment_status'),
        # Application logic must ensure uniqueness for (student_person_id, course_id) if course_section_id is NULL.
    )
    def __repr__(self): return f'<CourseEnrollment StudentPersonID: {self.student_person_id} CourseID: {self.course_id} Status: {self.status}>'
    def calculate_current_grade(self, final_fallback=True):
        total_weighted_score = 0.0; total_weights_considered = 0.0
        for sg in self.grades:
            ev = sg.course_evaluation
            if ev and ev.weight_in_course is not None and ev.weight_in_course > 0:
                actual_score = sg.numeric_score
                max_score = ev.max_score
                if actual_score is not None and max_score is not None and max_score > 0:
                    total_weighted_score += (actual_score / max_score) * ev.weight_in_course
                    total_weights_considered += ev.weight_in_course
        if total_weights_considered > 0: return round(total_weighted_score * 100, 2)
        if final_fallback and self.status in ['completed', 'failed'] and self.final_grade:
            try:
                if isinstance(self.final_grade, (int, float)): return float(self.final_grade)
                if isinstance(self.final_grade, str) and '%' in self.final_grade: return float(self.final_grade.replace('%','').strip())
            except ValueError: pass
        return None
    @property
    def current_grade_details(self):
        calc_grade = self.calculate_current_grade(final_fallback=False)
        if calc_grade is not None: return {'grade': calc_grade, 'type': 'calculated', 'display': f"{calc_grade}%"}
        if self.status in ['completed', 'failed'] and self.final_grade:
            try:
                if isinstance(self.final_grade, (int,float)): return {'grade': float(self.final_grade), 'type':'final_entry', 'display':str(self.final_grade)}
                if isinstance(self.final_grade, str) and '%' in self.final_grade: return {'grade': float(self.final_grade.replace('%','')), 'type':'final_entry', 'display':self.final_grade}
                return {'grade': self.final_grade, 'type':'final_entry_text', 'display':self.final_grade}
            except ValueError: return {'grade': self.final_grade, 'type':'final_entry_text', 'display':self.final_grade}
        return None
    @property
    def current_grade_display(self):
        details = self.current_grade_details
        return details['display'] if details else "-"

# --- Phase 5: Grading System Models ---
class GradeScale(db.Model):
    __tablename__ = 'grade_scales'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=True)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    scale_type = Column(String(50), nullable=False)
    school = relationship('School', backref=db.backref('grade_scales', lazy='dynamic'))
    grade_scale_levels = relationship('GradeScaleLevel', backref='grade_scale', lazy='dynamic', cascade="all, delete-orphan")
    __table_args__ = (UniqueConstraint('school_id', 'name', name='uq_school_gradingscale_name'),)
    def __repr__(self): return f'<GradeScale {self.name} (School ID: {self.school_id or "System"})>'

class GradeScaleLevel(db.Model):
    __tablename__ = 'grade_scale_levels'
    id = Column(Integer, primary_key=True, autoincrement=True)
    grade_scale_id = Column(Integer, ForeignKey('grade_scales.id', ondelete='CASCADE'), nullable=False)
    label = Column(String(100), nullable=False)
    numeric_value = Column(Float, nullable=True) # Changed from db.Float to Float
    min_score_inclusive = Column(Float, nullable=True) # Changed from db.Float to Float
    max_score_exclusive = Column(Float, nullable=True) # Changed from db.Float to Float
    is_passing_grade = Column(db.Boolean, default=True, nullable=False)
    def __repr__(self): return f'<GradeScaleLevel {self.label} (Scale: {self.grade_scale_id})>'
    def to_dict(self): return {'id':self.id, 'label':self.label, 'numeric_value':self.numeric_value, 'min_score_inclusive':self.min_score_inclusive, 'max_score_exclusive':self.max_score_exclusive, 'is_passing_grade':self.is_passing_grade}

class EvaluationType(db.Model):
    __tablename__ = 'evaluation_types'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    default_weight = Column(Float, nullable=True) # Changed from db.Float to Float
    school = relationship('School', backref=db.backref('evaluation_types', lazy='dynamic'))
    __table_args__ = (UniqueConstraint('school_id', 'name', name='uq_school_evaluationtype_name'),)
    def __repr__(self): return f'<EvaluationType {self.name} (School ID: {self.school_id or "System"})>'

class CourseEvaluation(db.Model):
    __tablename__ = 'course_evaluations'
    id = Column(Integer, primary_key=True, autoincrement=True)
    course_id = Column(Integer, ForeignKey('courses_new.id', ondelete='CASCADE'), nullable=False)
    evaluation_type_id = Column(Integer, ForeignKey('evaluation_types.id'), nullable=False)
    grade_scale_id = Column(Integer, ForeignKey('grade_scales.id'), nullable=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    max_score = Column(Float, nullable=True) # Changed from db.Float to Float
    due_date = Column(DateTime, nullable=True)
    weight_in_course = Column(Float, nullable=True) # Changed from db.Float to Float
    course = relationship('Course', backref=db.backref('evaluations', lazy='dynamic', cascade="all, delete-orphan"))
    evaluation_type = relationship('EvaluationType', backref=db.backref('course_instances', lazy='dynamic'))
    grade_scale = relationship('GradeScale', backref=db.backref('course_evaluations', lazy='dynamic'))
    def __repr__(self): return f'<CourseEvaluation {self.name} (Course ID: {self.course_id})>'

class StudentGrade(db.Model):
    __tablename__ = 'student_grades'
    id = Column(Integer, primary_key=True, autoincrement=True)
    course_enrollment_id = Column(Integer, ForeignKey('course_enrollments.id', ondelete='CASCADE'), nullable=False)
    course_evaluation_id = Column(Integer, ForeignKey('course_evaluations.id', ondelete='CASCADE'), nullable=False)
    grade_scale_level_id = Column(Integer, ForeignKey('grade_scale_levels.id'), nullable=True)
    numeric_score = Column(Float, nullable=True) # Changed from db.Float to Float
    text_grade = Column(String(255), nullable=True)
    comments = Column(Text, nullable=True)
    graded_by_person_id = Column(Integer, ForeignKey('persons.id'), nullable=True)
    grading_date = Column(DateTime, nullable=True, default=datetime.utcnow)
    course_enrollment = relationship('CourseEnrollment', backref=db.backref('grades', lazy='dynamic', cascade="all, delete-orphan"))
    course_evaluation = relationship('CourseEvaluation', backref=db.backref('student_grades', lazy='dynamic', cascade="all, delete-orphan"))
    grade_scale_level = relationship('GradeScaleLevel', backref=db.backref('student_grades', lazy='dynamic'))
    graded_by_person = relationship('Person', foreign_keys=[graded_by_person_id])
    __table_args__ = (UniqueConstraint('course_enrollment_id', 'course_evaluation_id', name='uq_student_evaluation_grade'),)
    def __repr__(self): return f'<StudentGrade Enr:{self.course_enrollment_id} Eval:{self.course_evaluation_id}>'

# --- Phase 7: Attendance Model ---
class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = Column(Integer, primary_key=True, autoincrement=True)
    course_section_id = Column(Integer, ForeignKey('course_sections.id', ondelete='CASCADE'), nullable=False)
    student_person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), nullable=False)
    attendance_date = Column(Date, nullable=False)
    status = Column(String(50), nullable=False)  # e.g., 'present', 'absent', 'late', 'excused'
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    course_section = relationship('CourseSection', backref=db.backref('attendance_records', lazy='dynamic', cascade="all, delete-orphan"))
    student_person = relationship('Person', backref=db.backref('attendance_records', lazy='dynamic', cascade="all, delete-orphan"))

    __table_args__ = (
        UniqueConstraint('course_section_id', 'student_person_id', 'attendance_date', name='uq_section_student_date_attendance'),
        CheckConstraint(status.in_(['present', 'absent', 'late', 'excused']), name='ck_attendance_status'),
    )

    def __repr__(self):
        return f'<Attendance ID:{self.id} Section:{self.course_section_id} Student:{self.student_person_id} Date:{self.attendance_date} Status:{self.status}>'
