from .. import db
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text, Float, UniqueConstraint, Boolean # Added Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
# from .organizational import School # For type hints
# from .academic import Course # For type hints
# from .enrollment import CourseEnrollment # For type hints
# from .user_access import Person # For type hints

class GradeScale(db.Model):
    __tablename__ = 'grade_scales'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=True) # Nullable for system-wide scales
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    scale_type = Column(String(50), nullable=False) # E.g., "Letter", "Numeric", "Pass/Fail"

    school = relationship('School', backref=db.backref('grade_scales', lazy='dynamic'))
    # grade_scale_levels relationship defined in GradeScaleLevel via backref
    __table_args__ = (UniqueConstraint('school_id', 'name', name='uq_school_gradingscale_name'),)
    def __repr__(self): return f'<GradeScale {self.name} (School ID: {self.school_id or "System"})>'

class GradeScaleLevel(db.Model):
    __tablename__ = 'grade_scale_levels'
    id = Column(Integer, primary_key=True, autoincrement=True)
    grade_scale_id = Column(Integer, ForeignKey('grade_scales.id', ondelete='CASCADE'), nullable=False)
    label = Column(String(100), nullable=False) # E.g., "A+", "Pass", "Excellent"
    numeric_value = Column(Float, nullable=True) # E.g., 4.0 for 'A'
    min_score_inclusive = Column(Float, nullable=True) # Min percentage/score for this level
    max_score_exclusive = Column(Float, nullable=True) # Max percentage/score for this level (exclusive)
    is_passing_grade = Column(Boolean, default=True, nullable=False)

    grade_scale = relationship('GradeScale', backref=db.backref('grade_scale_levels', lazy='dynamic', cascade="all, delete-orphan"))
    def __repr__(self): return f'<GradeScaleLevel {self.label} (Scale: {self.grade_scale_id})>'
    def to_dict(self): # Keep to_dict method as it was in the original model
        return {
            'id':self.id,
            'label':self.label,
            'numeric_value':self.numeric_value,
            'min_score_inclusive':self.min_score_inclusive,
            'max_score_exclusive':self.max_score_exclusive,
            'is_passing_grade':self.is_passing_grade
        }

class EvaluationType(db.Model):
    __tablename__ = 'evaluation_types'
    id = Column(Integer, primary_key=True, autoincrement=True)
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=True) # Nullable for system-wide types
    name = Column(String(100), nullable=False) # E.g., "Homework", "Exam", "Quiz"
    description = Column(Text, nullable=True)
    default_weight = Column(Float, nullable=True) # Default weight if used in a course

    school = relationship('School', backref=db.backref('evaluation_types', lazy='dynamic'))
    __table_args__ = (UniqueConstraint('school_id', 'name', name='uq_school_evaluationtype_name'),)
    def __repr__(self): return f'<EvaluationType {self.name} (School ID: {self.school_id or "System"})>'

class CourseEvaluation(db.Model):
    __tablename__ = 'course_evaluations'
    id = Column(Integer, primary_key=True, autoincrement=True)
    course_id = Column(Integer, ForeignKey('courses_new.id', ondelete='CASCADE'), nullable=False) # FK to courses_new
    evaluation_type_id = Column(Integer, ForeignKey('evaluation_types.id'), nullable=False)
    grade_scale_id = Column(Integer, ForeignKey('grade_scales.id'), nullable=True) # Optional specific grade scale for this eval
    name = Column(String(255), nullable=False) # E.g., "Midterm Exam", "Assignment 1"
    description = Column(Text, nullable=True)
    max_score = Column(Float, nullable=True) # Max possible score for this evaluation
    due_date = Column(DateTime, nullable=True)
    weight_in_course = Column(Float, nullable=True) # How much this evaluation contributes to the final course grade

    course = relationship('Course', backref=db.backref('evaluations', lazy='dynamic', cascade="all, delete-orphan"))
    evaluation_type = relationship('EvaluationType', backref=db.backref('course_instances', lazy='dynamic'))
    grade_scale = relationship('GradeScale', backref=db.backref('course_evaluations', lazy='dynamic'))
    def __repr__(self): return f'<CourseEvaluation {self.name} (Course ID: {self.course_id})>'

class StudentGrade(db.Model):
    __tablename__ = 'student_grades'
    id = Column(Integer, primary_key=True, autoincrement=True)
    course_enrollment_id = Column(Integer, ForeignKey('course_enrollments.id', ondelete='CASCADE'), nullable=False)
    course_evaluation_id = Column(Integer, ForeignKey('course_evaluations.id', ondelete='CASCADE'), nullable=False)
    grade_scale_level_id = Column(Integer, ForeignKey('grade_scale_levels.id'), nullable=True) # If a specific level from scale is assigned
    numeric_score = Column(Float, nullable=True) # Actual score achieved
    text_grade = Column(String(255), nullable=True) # Text representation if numeric_score isn't used or for comments
    comments = Column(Text, nullable=True)
    graded_by_person_id = Column(Integer, ForeignKey('persons.id'), nullable=True) # FK to persons
    grading_date = Column(DateTime, nullable=True, default=datetime.utcnow)

    course_enrollment = relationship('CourseEnrollment', backref=db.backref('grades', lazy='dynamic', cascade="all, delete-orphan"))
    course_evaluation = relationship('CourseEvaluation', backref=db.backref('student_grades', lazy='dynamic', cascade="all, delete-orphan"))
    grade_scale_level = relationship('GradeScaleLevel', backref=db.backref('student_grades', lazy='dynamic'))
    graded_by_person = relationship('Person', foreign_keys=[graded_by_person_id])

    __table_args__ = (UniqueConstraint('course_enrollment_id', 'course_evaluation_id', name='uq_student_evaluation_grade'),)
    def __repr__(self): return f'<StudentGrade Enr:{self.course_enrollment_id} Eval:{self.course_evaluation_id}>'
