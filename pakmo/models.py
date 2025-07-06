from . import db, login_manager
from flask_login import UserMixin
from sqlalchemy import Column, Integer, String, ForeignKey, Date, DateTime, Text, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import relationship
from datetime import datetime

# Needed for new User model later
# from flask_babel import lazy_gettext as _l

# =============================================================================
# 1. CORE INFRASTRUCTURE
# =============================================================================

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

    # Relationships
    # school_settings = relationship('SchoolSetting', backref='school', lazy='dynamic', cascade="all, delete-orphan")
    # roles = relationship('Role', backref='school', lazy='dynamic', cascade="all, delete-orphan")
    # school_memberships = relationship('SchoolMembership', backref='school', lazy='dynamic', cascade="all, delete-orphan")
    # staff_contracts = relationship('StaffContract', backref='school', lazy='dynamic', cascade="all, delete-orphan")
    # academic_periods = relationship('AcademicPeriod', backref='school', lazy='dynamic', cascade="all, delete-orphan")
    # education_levels = relationship('EducationLevel', backref='school', lazy='dynamic', cascade="all, delete-orphan")
    # subjects = relationship('Subject', backref='school', lazy='dynamic', cascade="all, delete-orphan")
    # courses = relationship('Course', backref='school', lazy='dynamic', cascade="all, delete-orphan")
    # enrollments = relationship('Enrollment', backref='school', lazy='dynamic', cascade="all, delete-orphan")
    # infraction_types = relationship('InfractionType', backref='school', lazy='dynamic', cascade="all, delete-orphan")
    # fee_templates = relationship('FeeTemplate', backref='school', lazy='dynamic', cascade="all, delete-orphan")
    # library_books = relationship('LibraryBook', backref='school', lazy='dynamic', cascade="all, delete-orphan")


    def __repr__(self):
        return f'<School {self.name}>'

class Department(db.Model):
    __tablename__ = 'departments' # Geographic departments
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True) # e.g., 'Ouest', 'Artibonite'

    # Relationships
    # cities = relationship('City', backref='department', lazy='dynamic')

    def __repr__(self):
        return f'<Department {self.name}>'

class City(db.Model):
    __tablename__ = 'cities'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    department_id = Column(Integer, ForeignKey('departments.id'), nullable=False)

    department = relationship('Department', backref=db.backref('cities', lazy='dynamic'))

    def __repr__(self):
        return f'<City {self.name}>'

class SchoolSetting(db.Model):
    __tablename__ = 'school_settings'
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), primary_key=True)
    setting_key = Column(String(100), primary_key=True)
    setting_value = Column(Text, nullable=False)

    school = relationship('School', backref=db.backref('settings', lazy='dynamic', cascade="all, delete-orphan"))

    def __repr__(self):
        return f'<SchoolSetting {self.school_id} - {self.setting_key}>'

# =============================================================================
# 2. PEOPLE, USERS & ROLES
# =============================================================================

class Person(db.Model):
    __tablename__ = 'persons'
    id = Column(Integer, primary_key=True, autoincrement=True)
    last_name = Column(String(100), nullable=False)
    first_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=True) # Added email to Person, nullable if user account primary email is username
    gender = Column(String(10), CheckConstraint("gender IN ('Male', 'Female', 'Other')"))
    birthday = Column(Date)
    nationality = Column(String(100), default='Haitian')
    photo_url = Column(Text)
    sne = Column(String(100), unique=True)  # Haitian Student National ID
    nif_cin = Column(String(100), unique=True) # Haitian Tax/National ID for adults
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    # user_account = relationship('User', backref='person', uselist=False, cascade="all, delete-orphan")
    # school_memberships = relationship('SchoolMembership', backref='person', lazy='dynamic', cascade="all, delete-orphan")
    # student_guardian_relationships_as_student = relationship('StudentGuardianRelationship', foreign_keys='StudentGuardianRelationship.student_person_id', backref='student', cascade="all, delete-orphan")
    # student_guardian_relationships_as_guardian = relationship('StudentGuardianRelationship', foreign_keys='StudentGuardianRelationship.guardian_person_id', backref='guardian', cascade="all, delete-orphan")
    # staff_contracts = relationship('StaffContract', backref='person', lazy='dynamic', cascade="all, delete-orphan")
    # courses_taught = relationship('Course', backref='teacher', lazy='dynamic', foreign_keys='Course.teacher_person_id')
    # enrollments = relationship('Enrollment', backref='student_person', lazy='dynamic', foreign_keys='Enrollment.student_person_id', cascade="all, delete-orphan")
    # behavior_incidents_as_student = relationship('BehaviorIncident', foreign_keys='BehaviorIncident.student_person_id', backref='student', cascade="all, delete-orphan")
    # behavior_incidents_reported_by = relationship('BehaviorIncident', foreign_keys='BehaviorIncident.reported_by_person_id', backref='reporter')
    # incident_actions_by = relationship('IncidentAction', foreign_keys='IncidentAction.action_by_person_id', backref='actor')
    # book_loans = relationship('BookLoan', backref='person', lazy='dynamic', cascade="all, delete-orphan")
    # contact_logs_student = relationship('ContactLog', foreign_keys='ContactLog.student_id', backref='student_person_contacted', cascade="all, delete-orphan")
    # contact_logs_staff = relationship('ContactLog', foreign_keys='ContactLog.contacted_by_id', backref='staff_person_contacting')
    # enrollments defined in CourseEnrollment model backref `student_person`

    def __repr__(self):
        return f'<Person {self.first_name} {self.last_name}>'

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, autoincrement=True)
    person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), unique=True)
    username = Column(String(100), nullable=False, unique=True)
    password_hash = Column(String(128), nullable=False)
    is_active_user = Column(Integer, default=1) # Renamed from is_active to avoid conflict with Flask-Login property

    person = relationship('Person', backref=db.backref('user_account', uselist=False, cascade="all, delete-orphan"))
    # user_roles = relationship('UserRole', backref='user', lazy='dynamic', cascade="all, delete-orphan")
    # leave_requests_approved_by = relationship('LeaveRequest', backref='approved_by_user', lazy='dynamic', foreign_keys='LeaveRequest.approved_by_user_id')
    # audit_logs = relationship('AuditLog', backref='user', lazy='dynamic', foreign_keys='AuditLog.user_id')


    # Flask-Login required properties/methods
    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self): # This is the Flask-Login property
        return self.is_active_user == 1

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)

    def __repr__(self):
        return f'<User {self.username}>'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class Role(db.Model):
    __tablename__ = 'roles'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=True) # Null for system-wide roles
    name = Column(String(100), nullable=False)
    description = Column(Text)

    school = relationship('School', backref=db.backref('roles', lazy='dynamic'))
    # user_roles = relationship('UserRole', backref='role', lazy='dynamic', cascade="all, delete-orphan")
    # role_permissions = relationship('RolePermission', backref='role', lazy='dynamic', cascade="all, delete-orphan")


    __table_args__ = (UniqueConstraint('school_id', 'name', name='uq_school_role_name'),)

    def __repr__(self):
        return f'<Role {self.name} (School ID: {self.school_id})>'

class UserRole(db.Model):
    __tablename__ = 'user_roles'
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    role_id = Column(Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True)

    user = relationship('User', backref=db.backref('user_roles_association', lazy='dynamic', cascade="all, delete-orphan"))
    role = relationship('Role', backref=db.backref('user_roles_association', lazy='dynamic', cascade="all, delete-orphan"))


    def __repr__(self):
        return f'<UserRole UserID: {self.user_id} RoleID: {self.role_id}>'

class Permission(db.Model):
    __tablename__ = 'permissions'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True) # e.g., 'student:create', 'grade:view'
    description = Column(Text)

    # role_permissions = relationship('RolePermission', backref='permission', lazy='dynamic', cascade="all, delete-orphan")

    def __repr__(self):
        return f'<Permission {self.name}>'

class RolePermission(db.Model):
    __tablename__ = 'role_permissions'
    role_id = Column(Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True)
    permission_id = Column(Integer, ForeignKey('permissions.id', ondelete='CASCADE'), primary_key=True)

    role = relationship('Role', backref=db.backref('role_permissions_association', lazy='dynamic', cascade="all, delete-orphan"))
    permission = relationship('Permission', backref=db.backref('role_permissions_association', lazy='dynamic', cascade="all, delete-orphan"))

    def __repr__(self):
        return f'<RolePermission RoleID: {self.role_id} PermissionID: {self.permission_id}>'

class SchoolMembership(db.Model):
    __tablename__ = 'school_memberships'
    person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), primary_key=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), primary_key=True)
    role = Column(String(50), CheckConstraint("role IN ('student', 'teacher', 'guardian', 'staff', 'admin')"), primary_key=True)
    school_specific_id = Column(String(100)) # e.g., Matricule Number
    status = Column(String(50), CheckConstraint("status IN ('active', 'inactive', 'alumni', 'archived')"), default='active')
    start_date = Column(Date)
    end_date = Column(Date)

    person = relationship('Person', backref=db.backref('school_memberships_association', lazy='dynamic', cascade="all, delete-orphan"))
    school = relationship('School', backref=db.backref('school_memberships_association', lazy='dynamic', cascade="all, delete-orphan"))

    def __repr__(self):
        return f'<SchoolMembership PersonID: {self.person_id} SchoolID: {self.school_id} Role: {self.role}>'

class StudentGuardianRelationship(db.Model):
    __tablename__ = 'student_guardian_relationships'
    student_person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), primary_key=True)
    guardian_person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), primary_key=True)
    relationship_type = Column(String(100), nullable=False) # e.g., 'Mother', 'Father'
    is_primary_contact = Column(Integer, default=0)

    student = relationship('Person', foreign_keys=[student_person_id], backref=db.backref('guardian_associations', lazy='dynamic', cascade="all, delete-orphan"))
    guardian = relationship('Person', foreign_keys=[guardian_person_id], backref=db.backref('student_associations', lazy='dynamic', cascade="all, delete-orphan"))

    def __repr__(self):
        return f'<StudentGuardianRelationship StudentID: {self.student_person_id} GuardianID: {self.guardian_person_id}>'

# =============================================================================
# ORGANIZATIONAL UNIT (Formerly Department from old schema)
# =============================================================================
class OrganizationalUnit(db.Model):
    __tablename__ = 'organizational_units' # Changed from 'department'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    # The 'users' relationship needs careful consideration.
    # Original: users = relationship('User', backref='department')
    # This might link to Persons (staff/teachers) via SchoolMembership or a dedicated staff role table in the future.
    # For now, we'll comment it out or make it a placeholder.
    # persons = relationship('Person', backref='organizational_unit') # Example, if Persons are directly linked

    # If this unit is specific to a school (likely for training centers)
    school_id = Column(Integer, ForeignKey('schools.id'), nullable=True)
    school = relationship('School', backref=db.backref('organizational_units', lazy='dynamic'))


    def __repr__(self):
        return f'<OrganizationalUnit {self.name}>'


# Placeholder for other old models that will be adapted or removed later
# (e.g., Course, CourseActivity, Enrollment, ActivityCompletion)

# =============================================================================
# 4. ACADEMIC STRUCTURE & OFFERINGS
# =============================================================================

class AcademicPeriod(db.Model):
    __tablename__ = 'academic_periods'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    name = Column(String(100), nullable=False)  # e.g., '2025-2026', 'Fall 2025'
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    parent_id = Column(Integer, ForeignKey('academic_periods.id', ondelete='CASCADE'), nullable=True) # To nest terms within a year

    school = relationship('School', backref=db.backref('academic_periods', lazy='dynamic', cascade="all, delete-orphan"))
    children_periods = relationship('AcademicPeriod', backref=db.backref('parent_period', remote_side=[id]), lazy='dynamic', cascade="all, delete-orphan")
    # courses = relationship('Course', backref='academic_period', lazy='dynamic')
    # enrollments = relationship('Enrollment', backref='academic_period', lazy='dynamic')
    # gpa_history_entries = relationship('GPAHistory', backref='academic_period', lazy='dynamic')


    def __repr__(self):
        return f'<AcademicPeriod {self.name} (School ID: {self.school_id})>'

class EducationLevel(db.Model):
    __tablename__ = 'education_levels'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    parent_id = Column(Integer, ForeignKey('education_levels.id', ondelete='CASCADE'), nullable=True) # Self-reference
    name = Column(String(100), nullable=False)  # e.g., 'Fondamental', '1ère AF'
    level_type_name = Column(String(100))      # Descriptive type: 'Cycle', 'Niveau'
    is_enrollable = Column(Integer, default=0) # Can students enroll directly? (1=Yes)

    school = relationship('School', backref=db.backref('education_levels', lazy='dynamic', cascade="all, delete-orphan"))
    children_levels = relationship('EducationLevel', backref=db.backref('parent_level', remote_side=[id]), lazy='dynamic', cascade="all, delete-orphan")
    # courses = relationship('Course', backref='education_level', lazy='dynamic')
    # enrollments = relationship('Enrollment', backref='education_level', lazy='dynamic')

    def __repr__(self):
        return f'<EducationLevel {self.name} (School ID: {self.school_id})>'

class Subject(db.Model):
    __tablename__ = 'subjects'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    name = Column(String(150), nullable=False)  # e.g., 'Mathématiques', 'Histoire'
    code = Column(String(50))

    school = relationship('School', backref=db.backref('subjects', lazy='dynamic', cascade="all, delete-orphan"))
    # courses = relationship('Course', backref='subject', lazy='dynamic')

    __table_args__ = (UniqueConstraint('school_id', 'name', name='uq_school_subject_name'),)

    def __repr__(self):
        return f'<Subject {self.name} (School ID: {self.school_id})>'

class Course(db.Model): # This is the NEW Course model
    __tablename__ = 'courses_new' # Using a temporary name to avoid conflict with any old 'courses' table if it exists
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    academic_period_id = Column(Integer, ForeignKey('academic_periods.id'), nullable=False)
    subject_id = Column(Integer, ForeignKey('subjects.id'), nullable=False)
    education_level_id = Column(Integer, ForeignKey('education_levels.id'), nullable=True) # Optional
    teacher_person_id = Column(Integer, ForeignKey('persons.id'), nullable=True) # Optional
    name = Column(String(255), nullable=False) # e.g., 'Mathématiques - 1ère AF - Section A'
    description = Column(Text)

    school = relationship('School', backref=db.backref('courses_new', lazy='dynamic', cascade="all, delete-orphan"))
    academic_period = relationship('AcademicPeriod', backref=db.backref('courses', lazy='dynamic'))
    subject = relationship('Subject', backref=db.backref('courses', lazy='dynamic'))
    education_level = relationship('EducationLevel', backref=db.backref('courses', lazy='dynamic'))
    teacher = relationship('Person', foreign_keys=[teacher_person_id], backref=db.backref('courses_taught', lazy='dynamic'))
    # course_enrollments = relationship('CourseEnrollment', backref='course', lazy='dynamic', cascade="all, delete-orphan")
    # evaluations = relationship('Evaluation', backref='course', lazy='dynamic', cascade="all, delete-orphan")
    # attendance_records = relationship('Attendance', backref='course', lazy='dynamic', cascade="all, delete-orphan")
    # contact_logs_for_course = relationship('ContactLog', backref='course_context', lazy='dynamic', foreign_keys='ContactLog.course_id') # If ContactLog needs course link

    def __repr__(self):
        return f'<Course {self.name} (ID: {self.id})>'

# =============================================================================
# 5. ENROLLMENT & ACADEMIC PROGRESS
# =============================================================================

class CourseEnrollment(db.Model):
    __tablename__ = 'course_enrollments'
    id = Column(Integer, primary_key=True, autoincrement=True)
    student_person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), nullable=False)
    course_id = Column(Integer, ForeignKey('courses_new.id', ondelete='CASCADE'), nullable=False) # Referencing new courses table
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False) # Denormalized for easier querying by school

    enrollment_date = Column(Date, nullable=False, default=datetime.utcnow)
    status = Column(String(50), nullable=False, default='enrolled') # e.g., 'enrolled', 'withdrawn', 'completed', 'failed'
    final_grade = Column(String(20), nullable=True) # Can be letter grade (A+), percentage (95%), or other format

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    student_person = relationship('Person', backref=db.backref('course_enrollments', lazy='dynamic', cascade="all, delete-orphan"))
    course = relationship('Course', backref=db.backref('student_enrollments', lazy='dynamic', cascade="all, delete-orphan")) # Course is the new 'courses_new'
    school = relationship('School', backref=db.backref('course_enrollments', lazy='dynamic', cascade="all, delete-orphan"))

    __table_args__ = (
        UniqueConstraint('student_person_id', 'course_id', name='uq_student_course_enrollment'),
        CheckConstraint(status.in_(['enrolled', 'withdrawn', 'completed', 'auditing', 'incomplete', 'failed', 'dropped']), name='ck_enrollment_status'),
    )

    def __repr__(self):
        return f'<CourseEnrollment StudentPersonID: {self.student_person_id} CourseID: {self.course_id} Status: {self.status}>'

# =============================================================================
# 6. GRADING SYSTEM
# =============================================================================

class GradeScale(db.Model):
    __tablename__ = 'grade_scales'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=True) # Nullable for system-wide scales
    name = Column(String(150), nullable=False) # e.g., "Standard A-F", "Numeric 0-100", "Pass/Fail", "Haitian Numeric"
    description = Column(Text, nullable=True)
    scale_type = Column(String(50), nullable=False) # e.g., 'letter', 'numeric_range', 'percentage', 'pass_fail', 'descriptive'

    # Relationships
    school = relationship('School', backref=db.backref('grade_scales', lazy='dynamic'))
    grade_scale_levels = relationship('GradeScaleLevel', backref='grade_scale', lazy='dynamic', cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint('school_id', 'name', name='uq_school_gradingscale_name'),)

    def __repr__(self):
        return f'<GradeScale {self.name} (School ID: {self.school_id or "System"})>'

class GradeScaleLevel(db.Model):
    __tablename__ = 'grade_scale_levels'
    id = Column(Integer, primary_key=True, autoincrement=True)
    grade_scale_id = Column(Integer, ForeignKey('grade_scales.id', ondelete='CASCADE'), nullable=False)
    label = Column(String(100), nullable=False) # e.g., "A", "Pass", "7.5-8.4", "Excellent", "Satisfactory"
    numeric_value = Column(db.Float, nullable=True) # Optional, for sorting/calculation if applicable (e.g., A=4.0, B=3.0 or a specific point value)
    min_score_inclusive = Column(db.Float, nullable=True) # Optional, for percentage/numeric_range scales (e.g., 90 for A, 7.5 for Haitian)
    max_score_exclusive = Column(db.Float, nullable=True) # Optional, for percentage/numeric_range scales (e.g., 101 for A (up to 100.99), 8.5 for Haitian 7.5-8.4 range)
    is_passing_grade = Column(db.Boolean, default=True, nullable=False)
    # order = Column(Integer, nullable=True) # Optional: for explicit ordering of levels if not by numeric_value

    # Relationship (backref defined in GradeScale)

    def __repr__(self):
        return f'<GradeScaleLevel {self.label} (Scale: {self.grade_scale_id})>'

class EvaluationType(db.Model):
    __tablename__ = 'evaluation_types'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=True) # Nullable for system-wide types
    name = Column(String(100), nullable=False) # e.g., "Examen Final", "Devoir", "Quiz", "Participation", "Projet de Classe"
    description = Column(Text, nullable=True)
    default_weight = Column(db.Float, nullable=True) # Optional: e.g., Quiz defaults to 10% (0.10) if not specified per course

    # Relationships
    school = relationship('School', backref=db.backref('evaluation_types', lazy='dynamic'))
    # course_evaluations = relationship('CourseEvaluation', backref='evaluation_type', lazy='dynamic') # Defined later

    __table_args__ = (UniqueConstraint('school_id', 'name', name='uq_school_evaluationtype_name'),)

    def __repr__(self):
        return f'<EvaluationType {self.name} (School ID: {self.school_id or "System"})>'

class CourseEvaluation(db.Model):
    __tablename__ = 'course_evaluations'
    id = Column(Integer, primary_key=True, autoincrement=True)
    course_id = Column(Integer, ForeignKey('courses_new.id', ondelete='CASCADE'), nullable=False)
    evaluation_type_id = Column(Integer, ForeignKey('evaluation_types.id'), nullable=False)
    # grade_scale_id: Optional. If null, might use course's default scale or allow raw scores.
    grade_scale_id = Column(Integer, ForeignKey('grade_scales.id'), nullable=True)
    name = Column(String(255), nullable=False) # e.g., "Midterm Exam", "Homework 1: Chapters 1-2"
    description = Column(Text, nullable=True)
    max_score = Column(db.Float, nullable=True) # Max possible score (e.g., 100, 20). Used if not strictly following levels of a grade_scale.
    due_date = Column(DateTime, nullable=True)
    weight_in_course = Column(db.Float, nullable=True) # e.g., 0.25 for 25% of the final grade for this course. Sum of weights for a course should ideally be 1.0.

    # Relationships
    course = relationship('Course', backref=db.backref('evaluations', lazy='dynamic', cascade="all, delete-orphan"))
    evaluation_type = relationship('EvaluationType', backref=db.backref('course_instances', lazy='dynamic'))
    grade_scale = relationship('GradeScale', backref=db.backref('course_evaluations', lazy='dynamic'))
    # student_grades = relationship('StudentGrade', backref='course_evaluation', lazy='dynamic', cascade="all, delete-orphan") # Defined later

    def __repr__(self):
        return f'<CourseEvaluation {self.name} (Course ID: {self.course_id})>'

class StudentGrade(db.Model):
    __tablename__ = 'student_grades'
    id = Column(Integer, primary_key=True, autoincrement=True)
    course_enrollment_id = Column(Integer, ForeignKey('course_enrollments.id', ondelete='CASCADE'), nullable=False)
    course_evaluation_id = Column(Integer, ForeignKey('course_evaluations.id', ondelete='CASCADE'), nullable=False)

    # Grade can be represented by a level from a scale OR a raw numeric score OR a text grade
    grade_scale_level_id = Column(Integer, ForeignKey('grade_scale_levels.id'), nullable=True)
    numeric_score = Column(db.Float, nullable=True) # Actual score, e.g. 85 (if max_score was 100)
    text_grade = Column(String(255), nullable=True) # For purely descriptive grades or overrides, e.g., "Exempt", "Incomplete"

    comments = Column(Text, nullable=True)
    graded_by_person_id = Column(Integer, ForeignKey('persons.id'), nullable=True) # Person who entered/confirmed the grade
    grading_date = Column(DateTime, nullable=True, default=datetime.utcnow)

    # Relationships
    course_enrollment = relationship('CourseEnrollment', backref=db.backref('grades', lazy='dynamic', cascade="all, delete-orphan"))
    course_evaluation = relationship('CourseEvaluation', backref=db.backref('student_grades', lazy='dynamic', cascade="all, delete-orphan"))
    grade_scale_level = relationship('GradeScaleLevel', backref=db.backref('student_grades', lazy='dynamic'))
    graded_by_person = relationship('Person', foreign_keys=[graded_by_person_id])

    __table_args__ = (
        UniqueConstraint('course_enrollment_id', 'course_evaluation_id', name='uq_student_evaluation_grade'),
        # Potentially a CheckConstraint to ensure at least one grade representation is present if grade_scale_level_id is null
        # e.g. CHECK ((grade_scale_level_id IS NOT NULL) OR (numeric_score IS NOT NULL) OR (text_grade IS NOT NULL))
    )

    def __repr__(self):
        return f'<StudentGrade Enrollment: {self.course_enrollment_id}, Eval: {self.course_evaluation_id}>'


# =============================================================================
# CONTACT LOG & MESSAGE TEMPLATE (from old schema, adapted)
# =============================================================================

class ContactLog(db.Model):
    __tablename__ = 'contact_log' # Keeping same table name for now
    id = db.Column(db.Integer, primary_key=True)
    student_person_id = db.Column(db.Integer, db.ForeignKey('persons.id'), nullable=False) # Changed from student_id, linked to Person
    contacted_by_person_id = db.Column(db.Integer, db.ForeignKey('persons.id'), nullable=False) # Changed from contacted_by_id, linked to Person
    # course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=True) # Optional course context - Revisit when Course is redefined
    contact_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    method = db.Column(db.String(50), nullable=True)  # e.g., "WhatsApp", "Email", "Call"
    reason = db.Column(db.String(255), nullable=True) # e.g., "Activity Gap", "Low Progress"
    notes = db.Column(db.Text, nullable=True)

    # Relationships
    student_person = db.relationship('Person', foreign_keys=[student_person_id],
                              backref=db.backref('contact_logs_received',
                                                 lazy='dynamic',
                                                 cascade="all, delete-orphan"))
    contacted_by_person = db.relationship('Person', foreign_keys=[contacted_by_person_id],
                                   backref=db.backref('contact_logs_made',
                                                      lazy='dynamic'))
    # course = db.relationship('Course', backref=db.backref('contact_logs', lazy='dynamic')) # Revisit

    def __repr__(self):
        return f'<ContactLog {self.id} for student person {self.student_person_id} on {self.contact_date}>'

class MessageTemplate(db.Model):
    __tablename__ = 'message_template' # Keeping same table name
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False, index=True) # e.g., "action_needed_whatsapp"
    template_text = Column(db.Text, nullable=False)
    description = Column(db.Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<MessageTemplate {self.name}>'

# =============================================================================
# SITE SETTINGS (from old schema, to be evaluated against SchoolSetting)
# =============================================================================
class SiteSetting(db.Model):
    __tablename__ = 'site_setting' # Keeping same table name
    id = Column(Integer, primary_key=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(db.Text, nullable=True)
    description = Column(db.Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<SiteSetting {self.key}>'
