from .. import db
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime
# from .user_access import Person # For type hints if needed

class ContactLog(db.Model):
    __tablename__ = 'contact_log'
    id = Column(Integer, primary_key=True, autoincrement=True) # Added autoincrement for clarity
    student_person_id = Column(Integer, ForeignKey('persons.id'), nullable=False)
    contacted_by_person_id = Column(Integer, ForeignKey('persons.id'), nullable=False)
    contact_date = Column(DateTime, nullable=False, default=datetime.utcnow)
    method = Column(String(50), nullable=True) # E.g., "Email", "Phone", "In-person"
    reason = Column(String(255), nullable=True) # E.g., "Attendance Issue", "Performance Concern"
    notes = Column(Text, nullable=True)

    # Renamed backrefs for clarity and to avoid potential clashes if Person has other 'contact_logs'
    student_person = relationship('Person', foreign_keys=[student_person_id], backref=db.backref('contact_logs_as_student', lazy='dynamic', cascade="all, delete-orphan"))
    contacted_by_person = relationship('Person', foreign_keys=[contacted_by_person_id], backref=db.backref('contact_logs_as_contacter', lazy='dynamic'))
    def __repr__(self): return f'<ContactLog {self.id} for student {self.student_person_id}>'

class MessageTemplate(db.Model):
    __tablename__ = 'message_template'
    id = Column(Integer, primary_key=True, autoincrement=True) # Added autoincrement for clarity
    name = Column(String(100), unique=True, nullable=False, index=True)
    template_text = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    def __repr__(self): return f'<MessageTemplate {self.name}>'
