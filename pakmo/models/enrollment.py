from .. import db
from sqlalchemy import Column, Integer, String, ForeignKey, Date, DateTime, Text, UniqueConstraint, CheckConstraint, Float
from sqlalchemy.orm import relationship
from datetime import datetime
# from .user_access import Person # For type hints if needed
# from .academic import Course, CourseSection # For type hints if needed
# from .organizational import School # For type hints if needed

class CourseEnrollment(db.Model):
    __tablename__ = 'course_enrollments'
    id = Column(Integer, primary_key=True, autoincrement=True)
    student_person_id = Column(Integer, ForeignKey('persons.id', ondelete='CASCADE'), nullable=False)
    course_id = Column(Integer, ForeignKey('courses_new.id', ondelete='CASCADE'), nullable=False) # FK to courses_new
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), nullable=False)
    enrollment_date = Column(Date, nullable=False, default=datetime.utcnow)
    status = Column(String(50), nullable=False, default='enrolled') # E.g., 'enrolled', 'withdrawn', 'completed'
    final_grade = Column(String(20), nullable=True) # Could be letter grade or numeric, or reference to GradeScaleLevel
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    course_section_id = Column(Integer, ForeignKey('course_sections.id', name='fk_course_enrollments_course_section_id_course_sections'), nullable=True)

    student_person = relationship('Person', backref=db.backref('course_enrollments', lazy='dynamic', cascade="all, delete-orphan"))
    course = relationship('Course', backref=db.backref('enrollments_to_course', lazy='dynamic')) # Changed backref from 'enrollments' to avoid clash if Course has other enrollment lists
    school = relationship('School', backref=db.backref('course_enrollments', lazy='dynamic', cascade="all, delete-orphan"))
    course_section = relationship('CourseSection', backref=db.backref('enrollments', lazy='dynamic', cascade="all, delete-orphan"))

    __table_args__ = (
        UniqueConstraint('student_person_id', 'course_section_id', name='uq_student_section_enrollment'), # If using sections
        # UniqueConstraint('student_person_id', 'course_id', name='uq_student_course_enrollment'), # If not using sections primarily
        CheckConstraint(status.in_(['enrolled', 'withdrawn', 'completed', 'auditing', 'incomplete', 'failed', 'dropped']), name='ck_enrollment_status'),
    )
    def __repr__(self): return f'<CourseEnrollment StudentPersonID: {self.student_person_id} CourseID: {self.course_id} Status: {self.status}>'

    # Methods like calculate_current_grade, current_grade_details, current_grade_display
    # depend on StudentGrade and CourseEvaluation, which are in grading.py.
    # These might need to be adjusted or moved if they cause circular dependencies
    # or if a service layer is preferred for such calculations.
    # For now, keep them here and ensure related models are imported correctly
    # (usually via string references or careful import order in models/__init__.py)

    def calculate_current_grade(self, final_fallback=True):
        # This method might require StudentGrade and CourseEvaluation models.
        # Ensure they are accessible, e.g. by importing them at the top of this file
        # or relying on SQLAlchemy's deferred resolution.
        # from .grading import StudentGrade, CourseEvaluation # This could create circular import if grading also imports enrollment
        # Better to rely on relationship backrefs or string references if models are in __init__.py

        total_weighted_score = 0.0
        total_weights_considered = 0.0

        # Assuming 'self.grades' is the backref from StudentGrade to CourseEnrollment
        for sg in self.grades: # type: ignore
            ev = sg.course_evaluation # type: ignore
            if ev and ev.weight_in_course is not None and ev.weight_in_course > 0: # type: ignore
                actual_score = sg.numeric_score # type: ignore
                max_score = ev.max_score # type: ignore
                if actual_score is not None and max_score is not None and max_score > 0:
                    total_weighted_score += (actual_score / max_score) * ev.weight_in_course # type: ignore
                    total_weights_considered += ev.weight_in_course # type: ignore

        if total_weights_considered > 0:
            return round(total_weighted_score * 100, 2) # Represent as percentage

        if final_fallback and self.status in ['completed', 'failed'] and self.final_grade:
            try:
                if isinstance(self.final_grade, (int, float)):
                    return float(self.final_grade)
                if isinstance(self.final_grade, str) and '%' in self.final_grade:
                    return float(self.final_grade.replace('%','').strip())
            except ValueError:
                pass # Could not convert final_grade to a number
        return None

    @property
    def current_grade_details(self):
        calc_grade = self.calculate_current_grade(final_fallback=False)
        if calc_grade is not None:
            return {'grade': calc_grade, 'type': 'calculated', 'display': f"{calc_grade}%"}

        if self.status in ['completed', 'failed'] and self.final_grade:
            # Try to interpret final_grade
            try:
                if isinstance(self.final_grade, (int,float)):
                    return {'grade': float(self.final_grade), 'type':'final_entry_numeric', 'display':str(self.final_grade)}
                if isinstance(self.final_grade, str) and '%' in self.final_grade:
                    return {'grade': float(self.final_grade.replace('%','')), 'type':'final_entry_percentage', 'display':self.final_grade}
                # If it's just a string (like 'A+', 'Pass'), return it as text
                return {'grade': self.final_grade, 'type':'final_entry_text', 'display':self.final_grade}
            except ValueError: # Should not happen if previous checks are fine
                 return {'grade': self.final_grade, 'type':'final_entry_text_error', 'display':self.final_grade}
        return None

    @property
    def current_grade_display(self):
        details = self.current_grade_details
        return details['display'] if details else "-"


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

    course_section = relationship('CourseSection', backref=db.backref('attendance_records', lazy='dynamic', cascade="all, delete-orphan"))
    student_person = relationship('Person', backref=db.backref('attendance_records', lazy='dynamic', cascade="all, delete-orphan"))

    __table_args__ = (
        UniqueConstraint('course_section_id', 'student_person_id', 'attendance_date', name='uq_section_student_date_attendance'),
        CheckConstraint(status.in_(['present', 'absent', 'late', 'excused']), name='ck_attendance_status'),
    )

    def __repr__(self):
        return f'<Attendance ID:{self.id} Section:{self.course_section_id} Student:{self.student_person_id} Date:{self.attendance_date} Status:{self.status}>'
