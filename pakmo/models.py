from . import db
from sqlalchemy import Column, Integer, String, ForeignKey, Date, DateTime
from sqlalchemy.orm import relationship

class Department(db.Model):
    __tablename__ = 'department'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    users = relationship('User', backref='department')

class User(db.Model):
    __tablename__ = 'user'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    department_id = Column(Integer, ForeignKey('department.id'), nullable=False)
    role = Column(String(50), nullable=False) # e.g., 'Student', 'Admin'
    phone_number = Column(String(20), nullable=True)
    professional_phone_number = Column(String(20), nullable=True)
    enrollments = relationship('Enrollment', backref='student')

class Course(db.Model):
    __tablename__ = 'course'
    id = Column(Integer, primary_key=True)
    name = Column(String(150), unique=True, nullable=False)
    category = Column(String(100)) # Nullable by default
    activities = relationship('CourseActivity', backref='course')
    enrollments = relationship('Enrollment', backref='course')

class CourseActivity(db.Model):
    __tablename__ = 'course_activity'
    id = Column(Integer, primary_key=True)
    course_id = Column(Integer, ForeignKey('course.id'), nullable=False)
    name = Column(String(150), nullable=False)
    order_index = Column(Integer, nullable=False) # Assuming order_index is mandatory
    completions = relationship('ActivityCompletion', backref='activity')

class Enrollment(db.Model):
    __tablename__ = 'enrollment'
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey('user.id'), nullable=False)
    course_id = Column(Integer, ForeignKey('course.id'), nullable=False)
    enrollment_date = Column(Date, nullable=False)
    activity_completions = relationship('ActivityCompletion', backref='enrollment')

class ActivityCompletion(db.Model):
    __tablename__ = 'activity_completion'
    id = Column(Integer, primary_key=True)
    enrollment_id = Column(Integer, ForeignKey('enrollment.id'), nullable=False)
    activity_id = Column(Integer, ForeignKey('course_activity.id'), nullable=False)
    completion_date = Column(DateTime, nullable=False)
