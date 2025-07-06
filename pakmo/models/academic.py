from .. import db
from sqlalchemy import Column, Integer, String, ForeignKey, Date, DateTime, Text, Time, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
# from .organizational import School # If direct type hints needed
# from .user_access import Person # If direct type hints needed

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
    level_type_name = Column(String(100)) # E.g., "Primary", "Secondary", "Higher Education"
    is_enrollable = Column(Integer, default=0) # Consider Boolean

    school = relationship('School', backref=db.backref('education_levels', lazy='dynamic', cascade="all, delete-orphan"))
    children_levels = relationship('EducationLevel', backref=db.backref('parent_level', remote_side=[id]), lazy='dynamic', cascade="all, delete-orphan")
    def __repr__(self): return f'<EducationLevel {self.name} (School ID: {self.school_id})>'

class Subject(db.Model):
    __tablename__ = 'subjects'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    name = Column(String(150), nullable=False)
    code = Column(String(50)) # E.g. "MATH101"

    school = relationship('School', backref=db.backref('subjects', lazy='dynamic', cascade="all, delete-orphan"))
    __table_args__ = (UniqueConstraint('school_id', 'name', name='uq_school_subject_name'),)
    def __repr__(self): return f'<Subject {self.name} (School ID: {self.school_id})>'

class Course(db.Model): # Renamed from courses_new for clarity if old is removed
    __tablename__ = 'courses_new' # Keep original table name for now to avoid migration complexities
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    academic_period_id = Column(Integer, ForeignKey('academic_periods.id'), nullable=False)
    subject_id = Column(Integer, ForeignKey('subjects.id'), nullable=False)
    education_level_id = Column(Integer, ForeignKey('education_levels.id'), nullable=True)
    teacher_person_id = Column(Integer, ForeignKey('persons.id'), nullable=True) # FK to persons table
    name = Column(String(255), nullable=False)
    description = Column(Text)

    school = relationship('School', backref=db.backref('courses_new', lazy='dynamic', cascade="all, delete-orphan")) # Match backref name
    academic_period = relationship('AcademicPeriod', backref=db.backref('courses', lazy='dynamic'))
    subject = relationship('Subject', backref=db.backref('courses', lazy='dynamic'))
    education_level = relationship('EducationLevel', backref=db.backref('courses', lazy='dynamic'))
    teacher = relationship('Person', foreign_keys=[teacher_person_id], backref=db.backref('courses_taught', lazy='dynamic'))
    def __repr__(self): return f'<Course {self.name} (ID: {self.id})>'

class CourseSection(db.Model):
    __tablename__ = 'course_sections'
    id = Column(Integer, primary_key=True, autoincrement=True)
    course_id = Column(Integer, ForeignKey('courses_new.id', ondelete='CASCADE'), nullable=False) # FK to courses_new
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    academic_period_id = Column(Integer, ForeignKey('academic_periods.id', ondelete='CASCADE'), nullable=False)
    section_identifier = Column(String(50), nullable=False) # E.g., "A", "001"
    teacher_person_id = Column(Integer, ForeignKey('persons.id'), nullable=True) # FK to persons table
    max_capacity = Column(Integer, nullable=True)
    meeting_days = Column(String(100), nullable=True) # E.g., "MWF", "TuTh"
    start_time = Column(Time, nullable=True)
    end_time = Column(Time, nullable=True)
    location = Column(String(100), nullable=True) # E.g., "Room 101", "Online"
    status = Column(String(50), default='active', nullable=False) # E.g., 'active', 'pending', 'full', 'cancelled'
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    course = relationship('Course', backref=db.backref('sections', lazy='dynamic', cascade="all, delete-orphan"))
    school = relationship('School', backref=db.backref('course_sections', lazy='dynamic'))
    academic_period = relationship('AcademicPeriod', backref=db.backref('course_sections', lazy='dynamic'))
    teacher = relationship('Person', foreign_keys=[teacher_person_id], backref=db.backref('sections_taught', lazy='dynamic'))

    __table_args__ = (
        UniqueConstraint('course_id', 'academic_period_id', 'section_identifier', name='uq_course_period_section_identifier'),
        # CheckConstraint for status can be added if specific values are known
        # CheckConstraint(status.in_(['active', 'pending_approval', 'full', 'cancelled', 'completed']), name='ck_section_status'), # From original
    )
    def __repr__(self): return f'<CourseSection ID:{self.id} {self.section_identifier}>'
